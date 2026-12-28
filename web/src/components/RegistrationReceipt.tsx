import { cn } from '../lib/cn';
import { formatPaletteLabel, type CopyBundle } from '../lib/i18n';
import { parseGridSize } from '../lib/presets';
import type { RegistrationPayload } from '../lib/types';
import { base64PngToDataUrl } from '../lib/validation';

interface RegistrationReceiptProps {
  copy: CopyBundle;
  payload: RegistrationPayload;
  onReset: () => void;
}

export function RegistrationReceipt({
  copy,
  payload,
  onReset,
}: RegistrationReceiptProps) {
  const size = parseGridSize(payload.grid_size);
  const src =
    payload.kind === 'predefined'
      ? payload.asset_url
      : base64PngToDataUrl(payload.native_1x_png);
  const scale = size.width <= 32 ? 2 : 1;
  const imgW = size.width * scale;
  const imgH = size.height * scale;

  return (
    <section
      role="status"
      aria-live="polite"
      className="pixel-shadow border-2 border-[var(--status-pass)] bg-[var(--surface-cream)] p-4 sm:p-5"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <div
            className={cn(
              'flex size-24 shrink-0 items-center justify-center overflow-hidden rounded-full border-2 border-[var(--ink-midnight)]',
              payload.badge === 'parchment' ? 'bg-[var(--surface-cream)]' : 'checker-cream',
            )}
          >
            <img
              src={src}
              alt={payload.kind === 'predefined' ? payload.name : 'Selected custom avatar'}
              width={imgW}
              height={imgH}
              style={
                size.width > 64
                  ? { width: '100%', height: '100%' }
                  : { width: `${imgW}px`, height: `${imgH}px` }
              }
              className="pixel-art max-h-full max-w-full object-contain"
            />
          </div>
          <div className="min-w-0 space-y-1">
            <h2 className="text-base font-bold text-[var(--status-pass)]">
              {copy.receiptHeading}
            </h2>
            <p className="text-sm text-[var(--ink-midnight)]">
              {payload.kind === 'predefined' ? copy.receiptPredefined : copy.receiptCustom}
            </p>
            <p className="font-pixel-badge tabular-nums text-xs text-[var(--ink-muted)]">
              {payload.kind === 'predefined'
                ? `${copy.receiptIdPrefix} ${payload.avatar_id} · ${payload.grid_size} · ${formatPaletteLabel(payload.palette)}`
                : `${payload.grid_size} · ${formatPaletteLabel(payload.palette_id)} · ${payload.telemetry.unique_colors} colors`}
              {' · '}
              {copy.receiptBadgePrefix}{' '}
              {payload.badge === 'parchment' ? copy.badgeParchment : copy.badgeNone}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onReset}
          className="min-h-11 shrink-0 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] px-4 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
        >
          {copy.receiptClear}
        </button>
      </div>
    </section>
  );
}
