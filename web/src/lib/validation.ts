import { isValidGridSize, SCALE_FACTORS } from './presets';
import type {
  ConversionResponse,
  GalleryResponse,
  HealthResponse,
  LockedPaletteId,
  PaletteId,
  PalettesResponse,
  ScaleFactor,
} from './types';

const PNG_BASE64_RE = /^iVBORw0KGgo[A-Za-z0-9+/]*={0,2}$/;
const HEX_COLOR_RE = /^#[0-9A-F]{6}$/;
const AVATAR_ID_RE = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const AVATAR_URL_RE = /^\/assets\/predefined-avatars\/[a-z0-9-]+\.png$/;

const PALETTE_ORDER: readonly PaletteId[] = [
  'Pixel16-32',
  'Pixel16-Medieval-32',
  'Pixel16-DarkFantasy-32',
  'Adaptive Oklab K-Means',
];

const EXPECTED_PALETTE_COUNTS: Record<PaletteId, number> = {
  'Pixel16-32': 32,
  'Pixel16-Medieval-32': 32,
  'Pixel16-DarkFantasy-32': 32,
  'Adaptive Oklab K-Means': 0,
};

const LOCKED_PALETTE_SET: ReadonlySet<string> = new Set<LockedPaletteId>([
  'Pixel16-32',
  'Pixel16-Medieval-32',
  'Pixel16-DarkFantasy-32',
]);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function assertHexList(value: unknown, label: string, minLen = 1, maxLen = 64): string[] {
  if (!Array.isArray(value) || value.length < minLen || value.length > maxLen) {
    throw new Error(`${label} must contain ${minLen} to ${maxLen} hex colors.`);
  }
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of value) {
    if (typeof item !== 'string' || !HEX_COLOR_RE.test(item)) {
      throw new Error(`${label} contains an invalid hex color.`);
    }
    if (seen.has(item)) {
      throw new Error(`${label} contains duplicate hex colors.`);
    }
    seen.add(item);
    out.push(item);
  }
  return out;
}

export function validateConversionResponse(raw: unknown): ConversionResponse {
  if (!isRecord(raw)) {
    throw new Error('Conversion response must be an object.');
  }
  const { native_1x_png, scaled_nx_png, palette_hex, manifest, telemetry } = raw;
  if (typeof native_1x_png !== 'string' || !PNG_BASE64_RE.test(native_1x_png)) {
    throw new Error('Missing or invalid native 1x PNG payload.');
  }
  if (typeof scaled_nx_png !== 'string' || !PNG_BASE64_RE.test(scaled_nx_png)) {
    throw new Error('Missing or invalid scaled PNG payload.');
  }
  const topHex = assertHexList(palette_hex, 'palette_hex');

  if (!isRecord(manifest) || !isRecord(telemetry)) {
    throw new Error('Missing manifest or telemetry in conversion response.');
  }
  if (typeof manifest.grid_size !== 'string' || !isValidGridSize(manifest.grid_size)) {
    throw new Error('Invalid manifest grid_size.');
  }
  if (
    typeof manifest.scale_factor !== 'number' ||
    !SCALE_FACTORS.includes(manifest.scale_factor as ScaleFactor)
  ) {
    throw new Error('Invalid manifest scale_factor.');
  }
  const manifestHex = assertHexList(manifest.palette_hex, 'manifest.palette_hex');
  if (
    topHex.length !== manifestHex.length ||
    topHex.some((color, idx) => color !== manifestHex[idx])
  ) {
    throw new Error('Palette hex lists in response and manifest do not match.');
  }
  if (typeof manifest.max_colors !== 'number' || !Number.isInteger(manifest.max_colors)) {
    throw new Error('Invalid manifest max_colors.');
  }
  if (telemetry.zero_mixel_pass !== true) {
    throw new Error('Zero-Mixel verification failed.');
  }
  if (telemetry.binary_alpha_pass !== true) {
    throw new Error('Binary alpha verification failed.');
  }
  if (
    typeof telemetry.unique_colors !== 'number' ||
    !Number.isInteger(telemetry.unique_colors) ||
    telemetry.unique_colors !== topHex.length ||
    telemetry.unique_colors > manifest.max_colors
  ) {
    throw new Error('Unique color count does not match palette budget.');
  }
  if (
    typeof telemetry.ssim_score !== 'number' ||
    !Number.isFinite(telemetry.ssim_score) ||
    telemetry.ssim_score < -1 ||
    telemetry.ssim_score > 1
  ) {
    throw new Error('Invalid SSIM score in telemetry.');
  }
  if (
    typeof telemetry.latency_ms !== 'number' ||
    !Number.isFinite(telemetry.latency_ms) ||
    telemetry.latency_ms < 0
  ) {
    throw new Error('Invalid latency readout in telemetry.');
  }
  if (
    telemetry.engine_mode !== 'v1_deterministic' &&
    telemetry.engine_mode !== 'v2_neural' &&
    telemetry.engine_mode !== 'v1_fallback'
  ) {
    throw new Error('Unknown engine mode in telemetry.');
  }
  if (
    telemetry.subject !== undefined &&
    telemetry.subject !== 'human' &&
    telemetry.subject !== 'character' &&
    telemetry.subject !== 'unknown'
  ) {
    throw new Error('Unknown subject label in telemetry.');
  }

  return raw as unknown as ConversionResponse;
}

export function validatePalettesResponse(raw: unknown): PalettesResponse {
  if (!isRecord(raw) || !Array.isArray(raw.palettes) || raw.palettes.length !== 4) {
    throw new Error('Palettes response must contain exactly 4 ordered entries.');
  }
  raw.palettes.forEach((entry, index) => {
    const expectedId = PALETTE_ORDER[index];
    if (!isRecord(entry) || entry.id !== expectedId) {
      throw new Error(`Palette entry ${index} must be ${expectedId}.`);
    }
    const expectedCount = EXPECTED_PALETTE_COUNTS[expectedId];
    assertHexList(entry.colors, expectedId, expectedCount, expectedCount);
  });
  return raw as unknown as PalettesResponse;
}

export function validateGalleryResponse(raw: unknown): GalleryResponse {
  if (!isRecord(raw) || !Array.isArray(raw.avatars)) {
    throw new Error('Gallery response must contain an avatars array.');
  }
  const seenIds = new Set<string>();
  for (const item of raw.avatars) {
    if (!isRecord(item)) {
      throw new Error('Invalid avatar entry in gallery.');
    }
    if (typeof item.id !== 'string' || !AVATAR_ID_RE.test(item.id) || seenIds.has(item.id)) {
      throw new Error('Gallery avatar IDs must be valid and unique.');
    }
    seenIds.add(item.id);
    if (typeof item.name !== 'string' || item.name.length < 1) {
      throw new Error('Gallery avatar name is required.');
    }
    if (item.grid_size !== '32x32' && item.grid_size !== '48x48' && item.grid_size !== '64x64') {
      throw new Error('Gallery avatar grid_size must be 32x32, 48x48, or 64x64.');
    }
    if (typeof item.palette !== 'string' || !LOCKED_PALETTE_SET.has(item.palette)) {
      throw new Error('Gallery avatar palette must be a locked Pixel16 palette ID.');
    }
    if (typeof item.asset_url !== 'string' || !AVATAR_URL_RE.test(item.asset_url)) {
      throw new Error('Gallery avatar asset_url must point to /assets/predefined-avatars/*.png.');
    }
  }
  return raw as unknown as GalleryResponse;
}

export function validateHealthResponse(raw: unknown): HealthResponse {
  if (
    !isRecord(raw) ||
    typeof raw.yunet !== 'boolean' ||
    typeof raw.cutout !== 'boolean' ||
    typeof raw.nafnet_student_v2 !== 'boolean'
  ) {
    throw new Error('Invalid health payload.');
  }
  return raw as unknown as HealthResponse;
}

export function formatPaletteHexFile(paletteHex: readonly string[]): string {
  return `${paletteHex.map((hex) => hex.replace(/^#/, '').toUpperCase()).join('\n')}\n`;
}

export function base64PngToDataUrl(base64: string): string {
  return `data:image/png;base64,${base64}`;
}

export function base64ToBlob(base64: string, mimeType: string): Blob {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return new Blob([bytes], { type: mimeType });
}

export function triggerDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
