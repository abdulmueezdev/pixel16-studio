import { registerCapabilities } from '@reticlehq/react';

if (import.meta.env.DEV) {
  registerCapabilities({
    testids: [
      'health-status',
      'health-cap-yunet',
      'health-cap-cutout',
      'health-cap-v2',
      'telemetry-engine-mode',
      'telemetry-subject',
      'avatar-circle-preview',
      'palette-option-pixel16',
      'palette-option-medieval',
      'palette-option-darkfantasy',
      'palette-option-adaptive',
      'theme-option-none',
      'theme-option-medieval',
      'theme-option-darkfantasy',
      'framing-option-contain',
      'framing-option-cover',
      'custom-grid-width',
      'custom-grid-height',
      'custom-grid-error',
    ],
    signals: [],
    stores: [],
  });
}

declare global {
  interface ImportMetaEnv {
    DEV: boolean;
  }
  interface ImportMeta {
    readonly env: ImportMetaEnv;
  }
}
