import type {
  ConvertParams,
  GridSize,
  OutlineMode,
  PaletteId,
  PresetId,
  ScaleFactor,
  ZoomFactor,
} from './types';

export const MAX_IMAGE_BYTES = 10_485_760;
export const MAX_IMAGE_PIXELS = 16_777_216;
export const ACCEPTED_IMAGE_TYPES = new Set(['image/png', 'image/jpeg']);

export const ALL_PALETTE_IDS: readonly PaletteId[] = [
  'DuoKhata-32',
  'Endesga 32',
  'DawnBringer 32',
  'Sweetie 16',
  'Adaptive Oklab K-Means',
];

export const RESTRICTED_PALETTE_IDS: ReadonlySet<PaletteId> = new Set([
  'Endesga 32',
  'DawnBringer 32',
  'Sweetie 16',
]);

export function isRestrictedPalette(paletteId: PaletteId): boolean {
  return RESTRICTED_PALETTE_IDS.has(paletteId);
}

export const SCALE_FACTORS: readonly ScaleFactor[] = [2, 4, 8];

export interface PresetSpec {
  id: PresetId;
  grids: readonly GridSize[];
  defaultGrid: GridSize;
  palettes: readonly PaletteId[];
  defaultPalette: PaletteId;
  maxColorsRange: (paletteId: PaletteId) => { min: number; max: number };
  defaultMaxColors: number;
  ditherSteps: readonly number[];
  defaultDither: number;
  allowRemoveBg: boolean;
  defaultRemoveBg: boolean;
  allowFaceCrop: boolean;
  defaultFaceCrop: boolean;
  allowedOutlines: readonly OutlineMode[];
  defaultOutline: OutlineMode;
}

export const PRESET_SPECS: Record<PresetId, PresetSpec> = {
  avatar: {
    id: 'avatar',
    grids: ['32x32', '48x48', '64x64'],
    defaultGrid: '48x48',
    palettes: ['Adaptive Oklab K-Means', 'DuoKhata-32'],
    defaultPalette: 'Adaptive Oklab K-Means',
    maxColorsRange: () => ({ min: 12, max: 24 }),
    defaultMaxColors: 16,
    ditherSteps: [0],
    defaultDither: 0,
    allowRemoveBg: true,
    defaultRemoveBg: true,
    allowFaceCrop: true,
    defaultFaceCrop: true,
    allowedOutlines: ['none', 'sel-out'],
    defaultOutline: 'sel-out',
  },
  icon: {
    id: 'icon',
    grids: ['16x16', '24x24'],
    defaultGrid: '16x16',
    palettes: ['DuoKhata-32'],
    defaultPalette: 'DuoKhata-32',
    maxColorsRange: () => ({ min: 6, max: 12 }),
    defaultMaxColors: 12,
    ditherSteps: [0],
    defaultDither: 0,
    allowRemoveBg: true,
    defaultRemoveBg: true,
    allowFaceCrop: false,
    defaultFaceCrop: false,
    allowedOutlines: ['sel-out'],
    defaultOutline: 'sel-out',
  },
  scene: {
    id: 'scene',
    grids: ['160x90', '256x144', '320x180'],
    defaultGrid: '256x144',
    palettes: ['DuoKhata-32', 'Adaptive Oklab K-Means'],
    defaultPalette: 'DuoKhata-32',
    maxColorsRange: (paletteId) =>
      paletteId === 'Adaptive Oklab K-Means'
        ? { min: 24, max: 64 }
        : { min: 24, max: 32 },
    defaultMaxColors: 32,
    ditherSteps: [0, 0.15, 0.2, 0.25, 0.3],
    defaultDither: 0,
    allowRemoveBg: false,
    defaultRemoveBg: false,
    allowFaceCrop: false,
    defaultFaceCrop: false,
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
): ConvertParams {
  if (prev.preset !== preset) {
    return createDefaultParams(preset);
  }
  const spec = PRESET_SPECS[preset];
  const palette_id = spec.palettes.includes(prev.palette_id)
    ? prev.palette_id
    : spec.defaultPalette;
  const range = spec.maxColorsRange(palette_id);
  const max_colors = clamp(prev.max_colors, range.min, range.max);
  const grid_size = spec.grids.includes(prev.grid_size)
    ? prev.grid_size
    : spec.defaultGrid;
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
): number {
  const { min, max } = PRESET_SPECS[preset].maxColorsRange(paletteId);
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
