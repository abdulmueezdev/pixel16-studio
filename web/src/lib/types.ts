export type PresetId = 'avatar' | 'icon' | 'scene';

export type GridSize = string;

export type AvatarGridSize = '32x32' | '48x48' | '64x64';

export type LockedPaletteId =
  | 'Pixel16-32'
  | 'Pixel16-Medieval-32'
  | 'Pixel16-DarkFantasy-32';

export type PaletteId = LockedPaletteId | 'Adaptive Oklab K-Means';

export type ThemeId = 'none' | 'medieval' | 'darkfantasy';

export type FramingMode = 'contain' | 'cover';

export type SubjectKind = 'human' | 'character' | 'unknown';

export type OutlineMode = 'none' | 'sel-out';

export type ScaleFactor = 2 | 3 | 4 | 8;

export type ZoomFactor = 1 | 2 | 4 | 8;

export type ZoomMode = 'fit' | ZoomFactor;

export type EngineMode = 'v1_deterministic' | 'v2_neural' | 'v1_fallback';

export type ErrorCode =
  | 'invalid_image'
  | 'invalid_request'
  | 'too_large'
  | 'unsupported_media'
  | 'cutout_unavailable'
  | 'invariant_failed'
  | 'catalog_unavailable'
  | 'network_error';

export type ApiMode = 'mock' | 'live';

export type MatteBackdrop = 'cream' | 'midnight';

export type BadgeTreatment = 'none' | 'parchment';

export interface PaletteEntry {
  id: PaletteId;
  colors: string[];
}

export interface PalettesResponse {
  palettes: PaletteEntry[];
}

export interface PredefinedAvatar {
  id: string;
  name: string;
  grid_size: AvatarGridSize;
  palette: LockedPaletteId;
  asset_url: string;
}

export interface GalleryResponse {
  avatars: PredefinedAvatar[];
}

export interface HealthResponse {
  yunet: boolean;
  cutout: boolean;
  nafnet_student_v2: boolean;
}

export interface ApiErrorPayload {
  error: {
    code: Exclude<ErrorCode, 'network_error'>;
    message: string;
    field: string | null;
  };
}

export interface ConversionManifest {
  preset: PresetId;
  grid_size: GridSize;
  scale_factor: ScaleFactor;
  palette_id: PaletteId;
  max_colors: number;
  palette_hex: string[];
}

export interface ConversionTelemetry {
  zero_mixel_pass: true;
  binary_alpha_pass: true;
  unique_colors: number;
  ssim_score: number;
  engine_mode: EngineMode;
  latency_ms: number;
  subject?: SubjectKind;
}

export interface ConversionResponse {
  native_1x_png: string;
  scaled_nx_png: string;
  palette_hex: string[];
  manifest: ConversionManifest;
  telemetry: ConversionTelemetry;
}

export interface ConvertResult {
  conversion: ConversionResponse;
  source: ApiMode;
  mockSampleDiffers: boolean;
}

export interface ConvertParams {
  preset: PresetId;
  grid_size: GridSize;
  palette_id: PaletteId;
  theme_id: ThemeId;
  framing: FramingMode;
  max_colors: number;
  dither_strength: number;
  remove_bg: boolean;
  face_crop: boolean;
  outline_mode: OutlineMode;
  scale_factor: ScaleFactor;
}

export type RegistrationPayload =
  | {
      kind: 'predefined';
      avatar_id: string;
      name: string;
      grid_size: AvatarGridSize;
      palette: LockedPaletteId;
      asset_url: string;
      badge: BadgeTreatment;
    }
  | {
      kind: 'custom';
      preset: PresetId;
      grid_size: GridSize;
      palette_id: PaletteId;
      native_1x_png: string;
      manifest: ConversionManifest;
      telemetry: ConversionTelemetry;
      badge: BadgeTreatment;
    };
