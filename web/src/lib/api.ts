import catalogJson from '../../../assets/predefined-avatars/catalog.json';
import mockResponses from '../../../contracts/mock_responses.json';
import { buildConvertFormData } from './presets';
import type {
  ApiErrorPayload,
  ApiMode,
  ConversionResponse,
  ConvertParams,
  ConvertResult,
  ErrorCode,
  GalleryResponse,
  HealthResponse,
  PalettesResponse,
} from './types';
import {
  validateConversionResponse,
  validateGalleryResponse,
  validateHealthResponse,
  validatePalettesResponse,
} from './validation';

export const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8000';

export class ApiClientError extends Error {
  readonly code: ErrorCode;
  readonly field: string | null;
  readonly status: number;
  readonly isNetworkError: boolean;

  constructor(options: {
    code: ErrorCode;
    message: string;
    field: string | null;
    status: number;
    isNetworkError?: boolean;
  }) {
    super(options.message);
    this.name = 'ApiClientError';
    this.code = options.code;
    this.field = options.field;
    this.status = options.status;
    this.isNetworkError = options.isNetworkError ?? false;
  }
}

export function resolveApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (typeof configured === 'string' && configured.trim().length > 0) {
    return configured.trim().replace(/\/$/, '');
  }
  // Empty base uses same-origin /api/v1 via the Vite proxy to 127.0.0.1:8000.
  return '';
}

export function displayApiTarget(): string {
  return resolveApiBaseUrl() || DEFAULT_API_BASE_URL;
}

export function resolveInitialApiMode(): ApiMode {
  if (typeof window !== 'undefined') {
    const modeParam = new URLSearchParams(window.location.search).get('mode');
    if (modeParam === 'mock' || modeParam === 'live') {
      return modeParam;
    }
  }
  if (import.meta.env.VITE_USE_MOCKS === 'true') {
    return 'mock';
  }
  return 'live';
}

function apiUrl(path: string): string {
  return `${resolveApiBaseUrl()}${path}`;
}

async function parseErrorResponse(res: Response): Promise<ApiClientError> {
  try {
    const body = (await res.json()) as Partial<ApiErrorPayload>;
    if (
      body.error &&
      typeof body.error.code === 'string' &&
      typeof body.error.message === 'string'
    ) {
      return new ApiClientError({
        code: body.error.code,
        message: body.error.message,
        field: typeof body.error.field === 'string' ? body.error.field : null,
        status: res.status,
      });
    }
  } catch {
    // Non-JSON error body falls through to generic HTTP error.
  }
  return new ApiClientError({
    code: res.status === 503 ? 'cutout_unavailable' : 'invariant_failed',
    message: 'Conversion request failed. Please try again.',
    field: null,
    status: res.status,
  });
}

async function fetchJson<T>(
  path: string,
  validate: (raw: unknown) => T,
  signal?: AbortSignal,
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(apiUrl(path), {
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err;
    }
    throw new ApiClientError({
      code: 'network_error',
      message: 'Cannot reach the conversion service. Check the local server or switch to Mock mode.',
      field: null,
      status: 0,
      isNetworkError: true,
    });
  }
  if (!res.ok) {
    throw await parseErrorResponse(res);
  }
  const raw = await res.json();
  try {
    return validate(raw);
  } catch (err) {
    throw new ApiClientError({
      code: 'invariant_failed',
      message: err instanceof Error ? err.message : 'Invalid API response.',
      field: null,
      status: res.status,
    });
  }
}

export async function fetchHealth(
  mode: ApiMode,
  signal?: AbortSignal,
): Promise<HealthResponse> {
  if (mode === 'mock') {
    return validateHealthResponse(mockResponses.health);
  }
  return fetchJson('/api/v1/health', validateHealthResponse, signal);
}

export async function fetchPalettes(
  mode: ApiMode,
  signal?: AbortSignal,
): Promise<PalettesResponse> {
  if (mode === 'mock') {
    return validatePalettesResponse(mockResponses.listPalettes);
  }
  return fetchJson('/api/v1/palettes', validatePalettesResponse, signal);
}

export async function fetchPredefinedAvatars(
  mode: ApiMode,
  signal?: AbortSignal,
): Promise<GalleryResponse> {
  if (mode === 'mock') {
    return validateGalleryResponse(catalogJson);
  }
  return fetchJson('/api/v1/avatars/predefined', validateGalleryResponse, signal);
}

function getMockFixture(preset: ConvertParams['preset']): ConversionResponse {
  if (preset === 'icon') {
    return validateConversionResponse(mockResponses.convertIcon);
  }
  if (preset === 'scene') {
    return validateConversionResponse(mockResponses.convertScene);
  }
  return validateConversionResponse(mockResponses.convert);
}

function differsFromSample(params: ConvertParams, fixture: ConversionResponse): boolean {
  const m = fixture.manifest;
  return (
    params.grid_size !== m.grid_size ||
    params.palette_id !== m.palette_id ||
    params.theme_id !== 'none' ||
    (params.preset === 'scene' && params.framing !== 'contain') ||
    params.max_colors !== m.max_colors ||
    params.scale_factor !== m.scale_factor ||
    params.dither_strength !== 0 ||
    params.remove_bg !== (params.preset === 'avatar' || params.preset === 'icon') ||
    params.face_crop !== (params.preset === 'avatar') ||
    params.outline_mode !== (params.preset === 'scene' ? 'none' : 'sel-out')
  );
}

export async function convertImage(
  mode: ApiMode,
  file: File,
  params: ConvertParams,
  signal?: AbortSignal,
): Promise<ConvertResult> {
  if (mode === 'mock') {
    const conversion = getMockFixture(params.preset);
    return {
      conversion,
      source: 'mock',
      mockSampleDiffers: differsFromSample(params, conversion),
    };
  }

  let res: Response;
  try {
    res = await fetch(apiUrl('/api/v1/convert'), {
      method: 'POST',
      body: buildConvertFormData(file, params),
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err;
    }
    throw new ApiClientError({
      code: 'network_error',
      message: 'Cannot reach the conversion service. Check the local server or switch to Mock mode.',
      field: null,
      status: 0,
      isNetworkError: true,
    });
  }

  if (!res.ok) {
    throw await parseErrorResponse(res);
  }
  const raw = await res.json();
  try {
    return {
      conversion: validateConversionResponse(raw),
      source: 'live',
      mockSampleDiffers: false,
    };
  } catch (err) {
    throw new ApiClientError({
      code: 'invariant_failed',
      message: err instanceof Error ? err.message : 'Conversion failed invariant checks.',
      field: null,
      status: res.status,
    });
  }
}

export function getBundledPalettes(): PalettesResponse {
  return validatePalettesResponse(mockResponses.listPalettes);
}
