import { cn } from '../lib/cn';
import type { CopyBundle } from '../lib/i18n';
import { parseGridSize } from '../lib/presets';
import type {
  ApiMode,
  BadgeTreatment,
  ConvertResult,
  EngineMode,
  MatteBackdrop,
  ZoomFactor,
} from '../lib/types';
import {
  base64PngToDataUrl,
  base64ToBlob,
  formatPaletteHexFile,
  triggerDownload,
} from '../lib/validation';
import type { ApiClientError } from '../lib/api';

interface PixelStageProps {
  copy: CopyBundle;
  apiMode: ApiMode;
  originalUrl: string | null;
  result: ConvertResult | null;
  invalidated: boolean;
  isConverting: boolean;
  error: ApiClientError | null;
  zoom: ZoomFactor;
  matte: MatteBackdrop;
  badge: BadgeTreatment;
  onZoomChange: (zoom: ZoomFactor) => void;
  onMatteChange: (matte: MatteBackdrop) => void;
  onBadgeChange: (badge: BadgeTreatment) => void;
  onRetry: () => void;
  onOpenGallery: () => void;
  onSwitchToMock: () => void;
  onConfirmCustom: () => void;
}

const ZOOM_OPTIONS: readonly ZoomFactor[] = [1, 2, 4, 8];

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

export function PixelStage({
  copy,
  apiMode,
  originalUrl,
  result,
  invalidated,
  isConverting,
  error,
  zoom,
  matte,
  badge,
  onZoomChange,
  onMatteChange,
  onBadgeChange,
  onRetry,
  onOpenGallery,
  onSwitchToMock,
  onConfirmCustom,
}: PixelStageProps) {
  const conversion = result?.conversion ?? null;
  const nativeSize = conversion ? parseGridSize(conversion.manifest.grid_size) : null;
  const displayWidth = nativeSize ? nativeSize.width * zoom : 0;
  const displayHeight = nativeSize ? nativeSize.height * zoom : 0;
  const backdropClass = matte === 'midnight' ? 'checker-midnight' : 'checker-cream';

  const handleDownload1x = () => {
    if (!conversion) return;
    const blob = base64ToBlob(conversion.native_1x_png, 'image/png');
    triggerDownload(
      blob,
      `pixel16-${conversion.manifest.preset}-${conversion.manifest.grid_size}-1x.png`,
    );
  };

  const handleDownloadNx = () => {
    if (!conversion) return;
    const blob = base64ToBlob(conversion.scaled_nx_png, 'image/png');
    triggerDownload(
      blob,
      `pixel16-${conversion.manifest.preset}-${conversion.manifest.grid_size}-${conversion.manifest.scale_factor}x.png`,
    );
  };

  const handleDownloadHex = () => {
    if (!conversion) return;
    const blob = new Blob([formatPaletteHexFile(conversion.palette_hex)], {
      type: 'text/plain;charset=utf-8',
    });
    triggerDownload(
      blob,
      `pixel16-${conversion.manifest.preset}-${conversion.manifest.grid_size}.hex`,
    );
  };

  const handleDownloadManifest = () => {
    if (!conversion) return;
    const blob = new Blob([`${JSON.stringify(conversion.manifest, null, 2)}\n`], {
      type: 'application/json;charset=utf-8',
    });
    triggerDownload(
      blob,
      `pixel16-${conversion.manifest.preset}-${conversion.manifest.grid_size}-manifest.json`,
    );
  };

  return (
    <section
      aria-label="Conversion preview stage"
      aria-busy={isConverting}
      className="pixel-shadow border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-4 sm:p-5"
    >
      <div className="mb-4 flex flex-col gap-3 border-b-2 border-[var(--ink-midnight)] pb-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold text-[var(--ink-muted)]">{copy.zoomLabel}</span>
          <div className="inline-flex border-2 border-[var(--ink-midnight)]" role="group" aria-label={copy.zoomLabel}>
            {ZOOM_OPTIONS.map((z) => {
              const active = zoom === z;
              return (
                <button
                  key={z}
                  type="button"
                  aria-pressed={active}
                  onClick={() => onZoomChange(z)}
                  className={cn(
                    'min-h-11 min-w-11 text-sm font-semibold tabular-nums focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                    active
                      ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                      : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                  )}
                >
                  {z}x
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold text-[var(--ink-muted)]">{copy.matteLabel}</span>
          <div className="inline-flex border-2 border-[var(--ink-midnight)]" role="group" aria-label={copy.matteLabel}>
            {(['cream', 'midnight'] as const).map((option) => {
              const active = matte === option;
              return (
                <button
                  key={option}
                  type="button"
                  aria-pressed={active}
                  onClick={() => onMatteChange(option)}
                  className={cn(
                    'min-h-11 px-3 text-sm font-semibold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                    active
                      ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                      : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                  )}
                >
                  {option === 'cream' ? copy.matteCream : copy.matteMidnight}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {isConverting && (
        <div
          role="status"
          aria-live="polite"
          className="mb-4 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-4 text-sm font-semibold text-[var(--ink-midnight)]"
        >
          {copy.stageLoading}
        </div>
      )}

      {!isConverting && error && (
        <div
          role="alert"
          className="mb-4 space-y-3 border-2 border-[var(--status-error)] bg-[var(--surface-linen)] p-4"
        >
          <div className="space-y-1">
            <h2 className="text-base font-bold text-[var(--status-error)]">
              {copy.errorTitle}
            </h2>
            <p className="text-sm text-[var(--ink-midnight)]">{error.message}</p>
            <p className="font-pixel-badge text-xs text-[var(--ink-muted)]">
              code: {error.code}
              {error.field ? ` | field: ${error.field}` : ''}
              {error.status ? ` | HTTP ${error.status}` : ''}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={onRetry}
              className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-4 text-sm font-bold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-linen)]"
            >
              {copy.retryAction}
            </button>
            <button
              type="button"
              onClick={onOpenGallery}
              className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-4 text-sm font-semibold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-linen)]"
            >
              {copy.openGalleryAction}
            </button>
            {apiMode === 'live' && (
              <button
                type="button"
                onClick={onSwitchToMock}
                className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-4 text-sm font-semibold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-linen)]"
              >
                {copy.switchToMock}
              </button>
            )}
          </div>
        </div>
      )}

      {invalidated && !conversion && !isConverting && !error && (
        <div
          role="status"
          aria-live="polite"
          className="mb-4 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-3 text-sm text-[var(--ink-muted)]"
        >
          {copy.stageInvalidated}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="min-w-0 space-y-2">
          <h2 className="text-sm font-bold text-[var(--ink-midnight)]">{copy.stageOriginal}</h2>
          <div className="flex min-h-56 items-center justify-center overflow-auto border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-3">
            {originalUrl ? (
              <img
                src={originalUrl}
                alt="Uploaded source preview"
                className="max-h-64 max-w-full object-contain"
              />
            ) : (
              <p className="text-pretty text-center text-sm text-[var(--ink-muted)]">
                {copy.stageEmptyBody}
              </p>
            )}
          </div>
        </div>

        <div className="min-w-0 space-y-2">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-[var(--ink-midnight)]">{copy.stageOutput}</h2>
            {nativeSize && (
              <span className="font-pixel-badge tabular-nums text-xs text-[var(--ink-muted)]">
                {nativeSize.width}x{nativeSize.height} @ {zoom}x = {displayWidth}x{displayHeight}px
              </span>
            )}
          </div>
          <div
            className={cn(
              'flex min-h-56 items-center justify-center overflow-auto border-2 border-[var(--ink-midnight)] p-3',
              backdropClass,
            )}
          >
            {conversion && nativeSize ? (
              <img
                src={base64PngToDataUrl(conversion.native_1x_png)}
                alt={`Converted ${conversion.manifest.preset} sprite ${conversion.manifest.grid_size}`}
                width={displayWidth}
                height={displayHeight}
                style={{ width: `${displayWidth}px`, height: `${displayHeight}px` }}
                className="pixel-art shrink-0 max-w-none"
              />
            ) : (
              <div className="max-w-xs border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-3 text-center">
                <p className="text-sm font-bold text-[var(--ink-midnight)]">
                  {copy.stageEmptyTitle}
                </p>
                <p className="mt-1 text-pretty text-xs text-[var(--ink-muted)]">
                  {originalUrl ? copy.stageReadyBody : copy.stageEmptyBody}
                </p>
              </div>
            )}
          </div>
        </div>
      </div>

      {conversion && result && (
        <div className="mt-4 space-y-4 border-t-2 border-[var(--ink-midnight)] pt-4">
          {result.source === 'mock' && result.mockSampleDiffers && (
            <p
              role="status"
              className="border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold-soft)] px-3 py-2 text-xs font-semibold text-[var(--ink-midnight)]"
            >
              {copy.mockSampleNotice}
            </p>
          )}

          {conversion.manifest.preset === 'avatar' && nativeSize && (
            <div className="flex flex-col gap-3 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-3">
                <div
                  className={cn(
                    'flex shrink-0 items-center justify-center overflow-hidden rounded-full border-2 border-[var(--ink-midnight)]',
                    nativeSize.width >= 64 ? 'size-32' : 'size-24',
                    badge === 'parchment' ? 'bg-[var(--surface-cream)]' : 'checker-cream',
                  )}
                >
                  <img
                    src={base64PngToDataUrl(conversion.native_1x_png)}
                    alt="Circular registration preview"
                    width={nativeSize.width * 2}
                    height={nativeSize.height * 2}
                    style={{
                      width: `${nativeSize.width * 2}px`,
                      height: `${nativeSize.height * 2}px`,
                    }}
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

              <div className="inline-flex shrink-0 border-2 border-[var(--ink-midnight)]" role="group" aria-label={copy.badgeToggleLabel}>
                {(['none', 'parchment'] as const).map((option) => (
                  <button
                    key={option}
                    type="button"
                    aria-pressed={badge === option}
                    onClick={() => onBadgeChange(option)}
                    className={cn(
                      'min-h-11 px-3 text-xs font-semibold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]',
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
            <h3 className="text-xs font-bold text-[var(--ink-muted)]">
              {copy.telemetryHeading}
            </h3>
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
            </div>
            {conversion.telemetry.engine_mode === 'v1_fallback' && (
              <p
                role="status"
                className="text-pretty text-xs font-semibold text-[var(--ink-midnight)]"
              >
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
                onClick={handleDownload1x}
                className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
              >
                {copy.export1x}
              </button>
              <button
                type="button"
                onClick={handleDownloadNx}
                className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
              >
                {conversion.manifest.scale_factor}x {copy.exportNx}
              </button>
              <button
                type="button"
                onClick={handleDownloadHex}
                className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
              >
                {copy.exportHex}
              </button>
              <button
                type="button"
                onClick={handleDownloadManifest}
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
      )}
    </section>
  );
}
