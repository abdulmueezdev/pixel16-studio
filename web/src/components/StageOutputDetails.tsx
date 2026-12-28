import { cn } from '../lib/cn';
import { formatSubjectLabel, type CopyBundle } from '../lib/i18n';
import type {
  BadgeTreatment,
  ConversionResponse,
  ConvertResult,
  EngineMode,
} from '../lib/types';
import {
  base64PngToDataUrl,
  base64ToBlob,
  formatPaletteHexFile,
  triggerDownload,
} from '../lib/validation';

interface StageOutputDetailsProps {
  copy: CopyBundle;
  result: ConvertResult;
  nativeSize: { width: number; height: number };
  badge: BadgeTreatment;
  onBadgeChange: (badge: BadgeTreatment) => void;
  onConfirmCustom: () => void;
}

function formatEngineLabel(mode: EngineMode, copy: CopyBundle): string {
  if (mode === 'v2_neural') return copy.engineV2Neural;
  if (mode === 'v1_fallback') return copy.engineV1Fallback;
  return copy.engineV1Deterministic;
}

function engineBadgeClass(mode: EngineMode): string {
  if (mode === 'v2_neural') {
    return 'border-[var(--status-pass)] bg-[var(--surface-linen)] text-[var(--status-pass)]';
  }
  if (mode === 'v1_fallback') {
    return 'border-[var(--ink-midnight)] bg-[var(--accent-gold-soft)] text-[var(--ink-midnight)]';
  }
  return 'border-[var(--ink-midnight)] bg-[var(--surface-cream)] text-[var(--ink-midnight)]';
}

function circleSizeClass(nativeWidth: number): string {
  if (nativeWidth >= 64) return 'size-36';
  if (nativeWidth >= 48) return 'size-28';
  return 'size-24';
}

function downloadArtifact(conversion: ConversionResponse, kind: '1x' | 'nx' | 'hex' | 'json') {
  const stem = `pixel16-${conversion.manifest.preset}-${conversion.manifest.grid_size}`;
  if (kind === '1x') {
    triggerDownload(base64ToBlob(conversion.native_1x_png, 'image/png'), `${stem}-1x.png`);
    return;
  }
  if (kind === 'nx') {
    triggerDownload(
      base64ToBlob(conversion.scaled_nx_png, 'image/png'),
      `${stem}-${conversion.manifest.scale_factor}x.png`,
    );
    return;
  }
  if (kind === 'hex') {
    triggerDownload(
      new Blob([formatPaletteHexFile(conversion.palette_hex)], {
        type: 'text/plain;charset=utf-8',
      }),
      `${stem}.hex`,
    );
    return;
  }
  triggerDownload(
    new Blob([`${JSON.stringify(conversion.manifest, null, 2)}\n`], {
      type: 'application/json;charset=utf-8',
    }),
    `${stem}-manifest.json`,
  );
}

export function StageOutputDetails({
  copy,
  result,
  nativeSize,
  badge,
  onBadgeChange,
  onConfirmCustom,
}: StageOutputDetailsProps) {
  const { conversion } = result;
  const circlePx = nativeSize.width * 2;

  return (
    <div className="mt-4 space-y-4 border-t-2 border-[var(--ink-midnight)] pt-4">
      {result.source === 'mock' && result.mockSampleDiffers && (
        <p
          role="status"
          className="border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold-soft)] px-3 py-2 text-xs font-semibold text-[var(--ink-midnight)]"
        >
          {copy.mockSampleNotice}
        </p>
      )}

      {conversion.manifest.preset === 'avatar' && (
        <div className="flex flex-col gap-3 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div
              className={cn(
                'flex shrink-0 items-center justify-center overflow-hidden rounded-full border-2 border-[var(--ink-midnight)]',
                circleSizeClass(nativeSize.width),
                badge === 'parchment' ? 'bg-[var(--surface-cream)]' : 'checker-cream',
              )}
            >
              <img
                src={base64PngToDataUrl(conversion.native_1x_png)}
                alt="Circular avatar preview"
                width={circlePx}
                height={circlePx}
                style={{ width: `${circlePx}px`, height: `${circlePx}px` }}
                className="pixel-art max-w-none"
              />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-[var(--ink-midnight)]">
                {copy.circularPreviewLabel}
              </p>
              <p className="text-pretty text-xs text-[var(--ink-muted)]">
                {copy.circularPreviewNote}
              </p>
            </div>
          </div>

          <div
            className="inline-flex shrink-0 gap-1.5"
            role="group"
            aria-label={copy.badgeToggleLabel}
          >
            {(['none', 'parchment'] as const).map((option) => (
              <button
                key={option}
                type="button"
                aria-pressed={badge === option}
                onClick={() => onBadgeChange(option)}
                className={cn(
                  'min-h-11 border-2 border-[var(--ink-midnight)] px-3 text-xs font-semibold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]',
                  badge === option
                    ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                    : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                )}
              >
                {option === 'none' ? copy.badgeNone : copy.badgeParchment}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2">
        <h3 className="text-xs font-bold text-[var(--ink-muted)]">{copy.telemetryHeading}</h3>
        <div className="flex flex-wrap gap-2">
          <span className="font-pixel-badge border-2 border-[var(--status-pass)] bg-[var(--surface-linen)] px-2.5 py-1 text-xs font-bold text-[var(--status-pass)]">
            {copy.zeroMixelPass}
          </span>
          <span className="font-pixel-badge border-2 border-[var(--status-pass)] bg-[var(--surface-linen)] px-2.5 py-1 text-xs font-bold text-[var(--status-pass)]">
            {copy.binaryAlphaPass}
          </span>
          <span className="font-pixel-badge tabular-nums border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-2.5 py-1 text-xs font-bold text-[var(--ink-midnight)]">
            {copy.colorsLabel} {conversion.telemetry.unique_colors}/{conversion.manifest.max_colors}
          </span>
          <span
            data-testid="telemetry-engine-mode"
            data-engine-mode={conversion.telemetry.engine_mode}
            className={cn(
              'font-pixel-badge border-2 px-2.5 py-1 text-xs font-bold',
              engineBadgeClass(conversion.telemetry.engine_mode),
            )}
          >
            {copy.engineLabel}: {formatEngineLabel(conversion.telemetry.engine_mode, copy)}
          </span>
          <span className="font-pixel-badge tabular-nums border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-2.5 py-1 text-xs font-bold text-[var(--ink-midnight)]">
            {copy.ssimLabel} {conversion.telemetry.ssim_score.toFixed(2)}
          </span>
          <span className="font-pixel-badge tabular-nums border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-2.5 py-1 text-xs font-bold text-[var(--ink-midnight)]">
            {copy.latencyLabel} {conversion.telemetry.latency_ms.toFixed(1)} ms
          </span>
          {conversion.telemetry.subject && (
            <span
              data-testid="telemetry-subject"
              data-subject={conversion.telemetry.subject}
              aria-live="polite"
              className="font-pixel-badge border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] px-2.5 py-1 text-xs font-bold text-[var(--ink-midnight)]"
            >
              {copy.subjectLabel}: {formatSubjectLabel(conversion.telemetry.subject)}
            </span>
          )}
        </div>
        {conversion.telemetry.engine_mode === 'v1_fallback' && (
          <p role="status" className="text-pretty text-xs font-semibold text-[var(--ink-midnight)]">
            {copy.engineFallbackNote}
          </p>
        )}
      </div>

      <div className="space-y-1.5">
        <h3 className="text-xs font-bold text-[var(--ink-muted)]">
          {copy.swatchesLabel} ({conversion.palette_hex.length})
        </h3>
        <ul className="flex flex-wrap gap-1.5" aria-label={copy.swatchesLabel}>
          {conversion.palette_hex.map((hex) => (
            <li
              key={hex}
              className="inline-flex items-center gap-1.5 border border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-1.5 py-1"
            >
              <span
                className="block size-3.5 border border-[var(--ink-midnight)]"
                style={{ backgroundColor: hex }}
                aria-hidden="true"
              />
              <span className="font-pixel-badge tabular-nums text-[11px] font-semibold text-[var(--ink-midnight)]">
                {hex}
              </span>
            </li>
          ))}
        </ul>
      </div>

      <div className="space-y-2 border-t-2 border-[var(--ink-midnight)] pt-3">
        <h3 className="text-xs font-bold text-[var(--ink-muted)]">{copy.exportsLabel}</h3>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => downloadArtifact(conversion, '1x')}
            className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
          >
            {copy.export1x}
          </button>
          <button
            type="button"
            onClick={() => downloadArtifact(conversion, 'nx')}
            className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
          >
            {conversion.manifest.scale_factor}x {copy.exportNx}
          </button>
          <button
            type="button"
            onClick={() => downloadArtifact(conversion, 'hex')}
            className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
          >
            {copy.exportHex}
          </button>
          <button
            type="button"
            onClick={() => downloadArtifact(conversion, 'json')}
            className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
          >
            {copy.exportManifest}
          </button>
        </div>

        {conversion.manifest.preset === 'avatar' && (
          <div className="pt-2">
            <button
              type="button"
              onClick={onConfirmCustom}
              className="pixel-press pixel-shadow-sm min-h-12 w-full border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-4 text-sm font-bold text-[var(--ink-midnight)] sm:w-auto focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
            >
              {copy.useAvatar}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
