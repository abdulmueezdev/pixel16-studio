import { registerCapabilities } from '@reticlehq/react';

if (import.meta.env.DEV) {
  registerCapabilities({
    testids: [
      'health-status',
      'health-cap-yunet',
      'health-cap-cutout',
      'health-cap-v2',
      'telemetry-engine-mode',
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
