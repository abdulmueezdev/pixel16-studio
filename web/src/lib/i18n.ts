import type { PaletteId, SubjectKind, ThemeId } from './types';

export function formatPaletteLabel(id: PaletteId): string {
  if (id === 'Adaptive Oklab K-Means') return 'Adaptive colors';
  if (id === 'Pixel16-32') return 'Pixel16-32';
  if (id === 'Pixel16-Medieval-32') return 'Medieval 32';
  if (id === 'Pixel16-DarkFantasy-32') return 'Dark Fantasy 32';
  return id;
}

export function formatThemeLabel(theme: ThemeId): string {
  if (theme === 'medieval') return 'Medieval Era';
  if (theme === 'darkfantasy') return 'Dark Fantasy';
  return 'None';
}

export function formatSubjectLabel(subject: SubjectKind): string {
  if (subject === 'human') return 'Human';
  if (subject === 'character') return 'Character';
  return 'Unknown';
}

export const COPY = {
  appTitle: 'Pixel16 Studio',
  appSubtitle: 'Turn photos into crisp 16-bit sprites, icons, and banners.',
  modeMock: 'Mock',
  modeLive: 'Live',
  mockBadge: 'MOCK MODE',
  offlineBanner: 'Live conversion service is offline. Switch to Mock mode to preview sample output.',
  healthChecking: 'Checking service status...',
  retryLive: 'Retry Live',
  switchToMock: 'Switch to Mock Mode',
  uploadLabel: 'Source image',
  uploadButton: 'Choose PNG or JPEG',
  uploadHint: 'Still PNG or JPEG up to 10 MiB. Drop here or pick a file.',
  uploadDropActive: 'Release to load image',
  clearPhoto: 'Remove',
  presetLabel: 'Preset',
  presetAvatar: 'Avatar',
  presetIcon: 'UI Icon',
  presetScene: 'Scene Banner',
  themeLabel: 'Theme',
  themeNone: 'None',
  themeMedieval: 'Medieval Era',
  themeDarkFantasy: 'Dark Fantasy',
  gridLabel: 'Output size',
  customWidthLabel: 'Width',
  customHeightLabel: 'Height',
  framingLabel: 'Framing',
  framingFit: 'Fit',
  framingFill: 'Fill',
  framingFitNote: 'Whole image kept inside frame on parchment.',
  framingFillNote: 'Center-cropped to fill the output aspect ratio.',
  avatarGrid32: '32×32 Mini',
  avatarGrid48: '48×48 Standard',
  avatarGrid64: '64×64 Detailed',
  paletteLabel: 'Palette',
  adaptiveLabel: 'Adaptive colors',
  adaptiveShort: 'Adaptive',
  paletteNote: 'Locked tables cap output at 32 colors. Adaptive supports up to 64.',
  maxColorsLabel: 'Max colors',
  faceCropLabel: 'Smart face crop',
  removeBgLabel: 'Background cutout',
  selOutLabel: '1px pixel outline',
  ditherLabel: 'Ordered dither',
  scaleLabel: 'Export scale',
  convertButton: 'Convert to 16-Bit',
  converting: 'Converting...',
  needPhotoHint: 'Choose a PNG or JPEG image before converting.',
  invalidGridHint: 'Fix the custom output size before converting.',
  stageOriginal: 'Original',
  stageOutput: 'Crisp pixel output',
  stageEmptyTitle: 'No preview yet',
  stageEmptyBody: 'Choose a PNG or JPEG image, then select Convert to 16-Bit.',
  stageFirstReadyBody: 'Image ready. Select Convert to 16-Bit to render your pixel art.',
  stageSettingsChangedBody: 'Settings changed. Select Convert to 16-Bit to render the updated output.',
  stageLoading: 'Converting image and checking pixel grid...',
  stageInvalidated: 'Previous output cleared after settings or input changed.',
  zoomLabel: 'Integer zoom',
  matteLabel: 'Backdrop',
  matteCream: 'Cream',
  matteMidnight: 'Midnight',
  mockSampleNotice: 'Mock mode returns built-in sample sprites instead of converting your uploaded photo.',
  circularPreviewLabel: 'Circle preview',
  badgeToggleLabel: 'Badge layer',
  badgeNone: 'None',
  badgeParchment: 'Parchment',
  circularPreviewNote: 'Presentation only. Downloaded PNG remains an unmasked square.',
  telemetryHeading: 'Output checks',
  zeroMixelPass: 'Zero-Mixel PASS',
  binaryAlphaPass: 'Binary Alpha PASS',
  colorsLabel: 'Colors',
  subjectLabel: 'Subject',
  engineLabel: 'Renderer',
  engineV1Deterministic: 'Deterministic',
  engineV2Neural: 'Neural',
  engineV1Fallback: 'Deterministic (fallback)',
  engineFallbackNote: 'Switched to the deterministic renderer to preserve image structure.',
  ssimLabel: 'Structure',
  latencyLabel: 'Time',
  swatchesLabel: 'Used swatches',
  exportsLabel: 'Exports',
  export1x: '1x PNG',
  exportNx: 'Scaled PNG',
  exportHex: 'Palette (.hex)',
  exportManifest: 'Metadata (.json)',
  errorTitle: 'Request failed',
  retryAction: 'Retry',
  fileUnsupported: 'Choose a PNG or JPEG file.',
  fileTooLarge: 'Choose an image up to 10 MiB.',
  fileEmpty: 'The selected file is empty.',
  healthReady: 'Service ready',
  healthUnavailable: 'Offline',
  capYunet: 'Face crop',
  capCutout: 'Cutout',
  capV2: 'Neural',
  capActive: 'On',
  capInactive: 'Off',
} as const;

export type CopyBundle = typeof COPY;
