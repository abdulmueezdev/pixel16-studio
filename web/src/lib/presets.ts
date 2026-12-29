import type {
  ConvertParams,
  FramingMode,
  GridSize,
  OutlineMode,
  PaletteEntry,
  PaletteId,
  PresetId,
  ScaleFactor,
  ThemeId,
  ZoomFactor,
} from './types';

export const MAX_IMAGE_BYTES = 10_485_760;
export const MAX_IMAGE_PIXELS = 16_777_216;
export const ACCEPTED_IMAGE_TYPES = new Set(['image/png', 'image/jpeg']);

export const MIN_GRID_AXIS = 8;
export const MAX_GRID_AXIS = 512;
export const MAX_GRID_AREA = 262_144;

const GRID_SIZE_RE =
  /^([8-9]|[1-9][0-9]|[1-4][0-9]{2}|50[0-9]|51[0-2])x([8-9]|[1-9][0-9]|[1-4][0-9]{2}|50[0-9]|51[0-2])$/;

export const ALL_PALETTE_IDS: readonly PaletteId[] = [
  'Pixel16-32',
  'Pixel16-Medieval-32',
  'Pixel16-DarkFantasy-32',
  'Adaptive Oklab K-Means',
];

export const THEME_IDS: readonly ThemeId[] = ['none', 'medieval', 'darkfantasy'];

export const FRAMING_MODES: readonly FramingMode[] = ['contain', 'cover'];

export const SCALE_FACTORS: readonly ScaleFactor[] = [2, 3, 4, 8];

export interface GridValidationResult {
  ok: boolean;
  message: string | null;
}

export function validateGridDimensions(width: number, height: number): GridValidationResult {
  if (!Number.isInteger(width) || !Number.isInteger(height)) {
    return {
      ok: false,
      message: `Enter whole numbers between ${MIN_GRID_AXIS} and ${MAX_GRID_AXIS}.`,
    };
  }
  if (
    width < MIN_GRID_AXIS ||
    width > MAX_GRID_AXIS ||
    height < MIN_GRID_AXIS ||
    height > MAX_GRID_AXIS
  ) {
    return {
      ok: false,
      message: `Each side must be between ${MIN_GRID_AXIS} and ${MAX_GRID_AXIS} pixels.`,
    };
  }
  const area = width * height;
  if (area > MAX_GRID_AREA) {
    return {
      ok: false,
      message: `Total size ${area.toLocaleString('en-US')} px exceeds ${MAX_GRID_AREA.toLocaleString('en-US')} px.`,
    };
  }
  return { ok: true, message: null };
}

export function isValidGridSize(grid: string): boolean {
  if (grid.length > 7 || !GRID_SIZE_RE.test(grid)) {
    return false;
  }
  const { width, height } = parseGridSize(grid);
  return width * height <= MAX_GRID_AREA;
}

export function maxColorsForPalette(
  paletteId: PaletteId,
  palettes?: readonly PaletteEntry[],
): number {
  if (paletteId === 'Adaptive Oklab K-Means') {
    return 64;
  }
  const tableLen = palettes?.find((entry) => entry.id === paletteId)?.colors.length;
  return tableLen && tableLen > 0 ? Math.min(64, tableLen) : 32;
}

export interface PresetSpec {
  id: PresetId;
  grids: readonly GridSize[];
  defaultGrid: GridSize;
  palettes: readonly PaletteId[];
  defaultPalette: PaletteId;
  minColors: number;
  maxColorsRange: (
    paletteId: PaletteId,
    palettes?: readonly PaletteEntry[],
  ) => { min: number; max: number };
  defaultMaxColors: number;
  ditherSteps: readonly number[];
  defaultDither: number;
  allowRemoveBg: boolean;
  defaultRemoveBg: boolean;
  allowFaceCrop: boolean;
  defaultFaceCrop: boolean;
  allowFraming: boolean;
  defaultFraming: FramingMode;
  allowedOutlines: readonly OutlineMode[];
  defaultOutline: OutlineMode;
}

export const PRESET_SPECS: Record<PresetId, PresetSpec> = {
  avatar: {
    id: 'avatar',
    grids: ['32x32', '48x48', '64x64'],
    defaultGrid: '48x48',
    palettes: ALL_PALETTE_IDS,
    defaultPalette: 'Adaptive Oklab K-Means',
    minColors: 12,
    maxColorsRange: (paletteId, palettes) => ({
      min: 12,
      max: maxColorsForPalette(paletteId, palettes),
    }),
    defaultMaxColors: 16,
    ditherSteps: [0],
    defaultDither: 0,
    allowRemoveBg: true,
    defaultRemoveBg: true,
    allowFaceCrop: true,
    defaultFaceCrop: true,
    allowFraming: false,
    defaultFraming: 'contain',
    allowedOutlines: ['none', 'sel-out'],
    defaultOutline: 'sel-out',
  },
  icon: {
    id: 'icon',
    grids: ['16x16', '24x24'],
    defaultGrid: '16x16',
    palettes: ALL_PALETTE_IDS,
    defaultPalette: 'Pixel16-32',
    minColors: 6,
    maxColorsRange: (paletteId, palettes) => ({
      min: 6,
      max: maxColorsForPalette(paletteId, palettes),
    }),
    defaultMaxColors: 12,
    ditherSteps: [0],
    defaultDither: 0,
    allowRemoveBg: true,
    defaultRemoveBg: true,
    allowFaceCrop: false,
    defaultFaceCrop: false,
    allowFraming: false,
    defaultFraming: 'contain',
    allowedOutlines: ['sel-out'],
    defaultOutline: 'sel-out',
  },
  scene: {
    id: 'scene',
    grids: ['160x90', '256x144', '320x180'],
    defaultGrid: '256x144',
    palettes: ALL_PALETTE_IDS,
    defaultPalette: 'Pixel16-32',
    minColors: 24,
    maxColorsRange: (paletteId, palettes) => ({
      min: 24,
      max: maxColorsForPalette(paletteId, palettes),
    }),
    defaultMaxColors: 32,
    ditherSteps: [0, 0.15, 0.2, 0.25, 0.3],
    defaultDither: 0,
    allowRemoveBg: false,
    defaultRemoveBg: false,
    allowFaceCrop: false,
    defaultFaceCrop: false,
    allowFraming: true,
    defaultFraming: 'contain',
    allowedOutlines: ['none'],
    defaultOutline: 'none',
  },
};

export function createDefaultParams(preset: PresetId): ConvertParams {
  const spec = PRESET_SPECS[preset];
  return {
    preset,
    grid_size: spec.defaultGrid,
    palette_id: spec.defaultPalette,
    theme_id: 'none',
    framing: spec.defaultFraming,
    max_colors: spec.defaultMaxColors,
    dither_strength: spec.defaultDither,
    remove_bg: spec.defaultRemoveBg,
    face_crop: spec.defaultFaceCrop,
    outline_mode: spec.defaultOutline,
    scale_factor: 4,
  };
}

export function normalizeParamsForPreset(
  preset: PresetId,
  prev: ConvertParams,
  palettes?: readonly PaletteEntry[],
): ConvertParams {
  if (prev.preset !== preset) {
    return createDefaultParams(preset);
  }
  const spec = PRESET_SPECS[preset];
  const palette_id = spec.palettes.includes(prev.palette_id)
    ? prev.palette_id
    : spec.defaultPalette;
  const range = spec.maxColorsRange(palette_id, palettes);
  const max_colors = clamp(prev.max_colors, range.min, range.max);
  const grid_size = isValidGridSize(prev.grid_size) ? prev.grid_size : spec.defaultGrid;
  const theme_id = THEME_IDS.includes(prev.theme_id) ? prev.theme_id : 'none';
  const framing = spec.allowFraming && FRAMING_MODES.includes(prev.framing)
    ? prev.framing
    : spec.defaultFraming;
  const dither_strength = spec.ditherSteps.includes(prev.dither_strength)
    ? prev.dither_strength
    : spec.defaultDither;
  const outline_mode = spec.allowedOutlines.includes(prev.outline_mode)
    ? prev.outline_mode
    : spec.defaultOutline;

  return {
    preset,
    grid_size,
    palette_id,
    theme_id,
    framing,
    max_colors,
    dither_strength,
    remove_bg: spec.allowRemoveBg ? prev.remove_bg : false,
    face_crop: spec.allowFaceCrop ? prev.face_crop : false,
    outline_mode,
    scale_factor: SCALE_FACTORS.includes(prev.scale_factor) ? prev.scale_factor : 4,
  };
}

export function clampMaxColorsForPalette(
  preset: PresetId,
  paletteId: PaletteId,
  current: number,
  palettes?: readonly PaletteEntry[],
): number {
  const { min, max } = PRESET_SPECS[preset].maxColorsRange(paletteId, palettes);
  return clamp(current, min, max);
}

export function parseGridSize(grid: GridSize): { width: number; height: number } {
  const [w, h] = grid.split('x').map(Number);
  return { width: w, height: h };
}

export function validateImageFile(
  file: File,
): { ok: true } | { ok: false; code: 'unsupported_media' | 'too_large' | 'invalid_image' } {
  const nameLower = file.name.toLowerCase();
  const hasSupportedExt =
    nameLower.endsWith('.png') || nameLower.endsWith('.jpg') || nameLower.endsWith('.jpeg');
  if (file.type && !ACCEPTED_IMAGE_TYPES.has(file.type)) {
    return { ok: false, code: 'unsupported_media' };
  }
  if (!file.type && !hasSupportedExt) {
    return { ok: false, code: 'unsupported_media' };
  }
  if (file.size === 0) {
    return { ok: false, code: 'invalid_image' };
  }
  if (file.size > MAX_IMAGE_BYTES) {
    return { ok: false, code: 'too_large' };
  }
  return { ok: true };
}

export function buildConvertFormData(file: File, params: ConvertParams): FormData {
  const form = new FormData();
  form.append('image', file);
  form.append('preset', params.preset);
  form.append('grid_size', params.grid_size);
  form.append('palette_id', params.palette_id);
  form.append('theme_id', params.theme_id);
  if (params.preset === 'scene') {
    form.append('framing', params.framing);
  }
  form.append('max_colors', String(Math.round(params.max_colors)));
  form.append('dither_strength', String(params.dither_strength));
  form.append('remove_bg', params.remove_bg ? 'true' : 'false');
  form.append('face_crop', params.face_crop ? 'true' : 'false');
  form.append('outline_mode', params.outline_mode);
  form.append('scale_factor', String(params.scale_factor));
  return form;
}

const ZOOM_STEPS: readonly ZoomFactor[] = [1, 2, 4, 8];

export function computeFitIntegerZoom(
  nativeWidth: number,
  availableWidth: number,
  maxAutoZoom: ZoomFactor = 4,
): ZoomFactor {
  if (nativeWidth <= 0 || availableWidth <= 0) {
    return 1;
  }
  let best: ZoomFactor = 1;
  for (const step of ZOOM_STEPS) {
    if (step <= maxAutoZoom && nativeWidth * step <= availableWidth) {
      best = step;
    }
  }
  return best;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
