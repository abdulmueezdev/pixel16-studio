import { useEffect, useRef, useState } from 'react';
import type { ApiClientError } from '../lib/api';
import { cn } from '../lib/cn';
import type { CopyBundle } from '../lib/i18n';
import { computeFitIntegerZoom, parseGridSize } from '../lib/presets';
import type {
  ApiMode,
  BadgeTreatment,
  ConvertResult,
  FramingMode,
  MatteBackdrop,
  ZoomFactor,
  ZoomMode,
} from '../lib/types';
import { base64PngToDataUrl } from '../lib/validation';
import { StageOutputDetails } from './StageOutputDetails';

interface PixelStageProps {
  copy: CopyBundle;
  apiMode: ApiMode;
  originalUrl: string | null;
  fileDimensions?: { width: number; height: number } | null;
  framing: FramingMode;
  result: ConvertResult | null;
  invalidated: boolean;
  isConverting: boolean;
  error: ApiClientError | null;
  zoom: ZoomMode;
  matte: MatteBackdrop;
  badge: BadgeTreatment;
  onZoomChange: (zoom: ZoomMode) => void;
  onMatteChange: (matte: MatteBackdrop) => void;
  onBadgeChange: (badge: BadgeTreatment) => void;
  onRetry: () => void;
  onOpenGallery: () => void;
  onSwitchToMock: () => void;
  onConfirmCustom: () => void;
}

const ZOOM_OPTIONS: readonly ZoomMode[] = ['fit', 1, 2, 4, 8];
const VIEWPORT_PADDING_PX = 24;

export function PixelStage({
  copy,
  apiMode,
  originalUrl,
  fileDimensions,
  framing,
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
  const outputViewportRef = useRef<HTMLDivElement>(null);
  const [availableWidth, setAvailableWidth] = useState(0);

  useEffect(() => {
    const node = outputViewportRef.current;
    if (!node) return;
    const measure = () => {
      setAvailableWidth(Math.max(0, node.clientWidth - VIEWPORT_PADDING_PX));
    };
    measure();
    if (typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  const conversion = result?.conversion ?? null;
  const nativeSize = conversion ? parseGridSize(conversion.manifest.grid_size) : null;
  const isOpaqueScene = conversion?.manifest.preset === 'scene';
  const maxAutoZoom: ZoomFactor = isOpaqueScene ? 2 : 4;
  const effectiveZoom: ZoomFactor =
    zoom === 'fit' && nativeSize
      ? availableWidth > 0
        ? computeFitIntegerZoom(nativeSize.width, availableWidth, maxAutoZoom)
        : maxAutoZoom
      : zoom === 'fit'
        ? 4
        : zoom;
  const displayWidth = nativeSize ? nativeSize.width * effectiveZoom : 0;
  const displayHeight = nativeSize ? nativeSize.height * effectiveZoom : 0;

  const backdropClass =
    !conversion || isOpaqueScene
      ? matte === 'midnight' && conversion
        ? 'bg-[var(--ink-midnight)]'
        : 'bg-[var(--surface-linen)]'
      : matte === 'midnight'
        ? 'checker-midnight'
        : 'checker-cream';

  const sceneAspectMismatch =
    isOpaqueScene &&
    nativeSize &&
    fileDimensions &&
    fileDimensions.height > 0 &&
    Math.abs(fileDimensions.width / fileDimensions.height - nativeSize.width / nativeSize.height) >
      0.05;

  return (
    <section
      aria-label="Conversion preview stage"
      aria-busy={isConverting}
      className="pixel-shadow border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-4 sm:p-5"
    >
      <div className="mb-4 flex flex-col gap-3 border-b-2 border-[var(--ink-midnight)] pb-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold text-[var(--ink-muted)]">{copy.zoomLabel}</span>
          <div className="inline-flex flex-wrap gap-1.5" role="group" aria-label={copy.zoomLabel}>
            {ZOOM_OPTIONS.map((z) => {
              const active = zoom === z;
              const label = z === 'fit' ? 'Fit' : `${z}x`;
              return (
                <button
                  key={label}
                  type="button"
                  aria-pressed={active}
                  onClick={() => onZoomChange(z)}
                  className={cn(
                    'min-h-11 min-w-11 border-2 border-[var(--ink-midnight)] px-2 text-sm font-semibold tabular-nums focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                    active
                      ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                      : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                  )}
                >
                  {label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold text-[var(--ink-muted)]">{copy.matteLabel}</span>
          <div className="inline-flex gap-1.5" role="group" aria-label={copy.matteLabel}>
            {(['cream', 'midnight'] as const).map((option) => {
              const active = matte === option;
              return (
                <button
                  key={option}
                  type="button"
                  aria-pressed={active}
                  onClick={() => onMatteChange(option)}
                  className={cn(
                    'min-h-11 border-2 border-[var(--ink-midnight)] px-3 text-sm font-semibold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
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
            <h2 className="text-base font-bold text-[var(--status-error)]">{copy.errorTitle}</h2>
            <p className="text-sm text-[var(--ink-midnight)]">{error.message}</p>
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

      <div
        className={cn(
          'grid grid-cols-1 gap-4',
          !isOpaqueScene && 'md:grid-cols-[200px_minmax(0,1fr)]',
        )}
      >
        <div className="min-w-0 space-y-2">
          <h2 className="text-sm font-bold text-[var(--ink-midnight)]">{copy.stageOriginal}</h2>
          <div
            className={cn(
              'flex overflow-auto border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-3',
              isOpaqueScene ? 'min-h-36' : 'min-h-48',
            )}
          >
            {originalUrl ? (
              <img
                src={originalUrl}
                alt="Uploaded source preview"
                className={cn(
                  'm-auto max-w-full object-contain',
                  isOpaqueScene ? 'max-h-40' : 'max-h-48',
                )}
              />
            ) : (
              <p className="m-auto text-pretty text-center text-sm text-[var(--ink-muted)]">
                {copy.stageEmptyBody}
              </p>
            )}
          </div>
          {sceneAspectMismatch && fileDimensions && nativeSize && (
            <p className="text-xs font-semibold tabular-nums text-[var(--ink-muted)]">
              {framing === 'contain'
                ? `Whole image preserved inside ${nativeSize.width}×${nativeSize.height} from ${fileDimensions.width}×${fileDimensions.height}.`
                : `Center-cropped to ${nativeSize.width}×${nativeSize.height} from ${fileDimensions.width}×${fileDimensions.height}.`}
            </p>
          )}
        </div>

        <div className="min-w-0 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-[var(--ink-midnight)]">{copy.stageOutput}</h2>
            {nativeSize && (
              <span className="font-pixel-badge tabular-nums text-xs text-[var(--ink-muted)]">
                {nativeSize.width}x{nativeSize.height} @ {effectiveZoom}x = {displayWidth}x{displayHeight}px
              </span>
            )}
          </div>
          <div
            ref={outputViewportRef}
            data-testid="pixel-output-viewport"
            data-backdrop={isOpaqueScene || !conversion ? 'solid' : 'checker'}
            className={cn(
              'flex min-h-56 overflow-auto border-2 border-[var(--ink-midnight)] p-3',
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
                className="pixel-art m-auto max-w-none shrink-0"
              />
            ) : (
              <div className="m-auto max-w-xs border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-3 text-center">
                <p className="text-sm font-bold text-[var(--ink-midnight)]">
                  {copy.stageEmptyTitle}
                </p>
                <p className="mt-1 text-pretty text-xs text-[var(--ink-muted)]">
                  {originalUrl
                    ? invalidated
                      ? copy.stageSettingsChangedBody
                      : copy.stageFirstReadyBody
                    : copy.stageEmptyBody}
                </p>
              </div>
            )}
          </div>
        </div>
      </div>

      {conversion && result && nativeSize && (
        <StageOutputDetails
          copy={copy}
          result={result}
          nativeSize={nativeSize}
          badge={badge}
          onBadgeChange={onBadgeChange}
          onConfirmCustom={onConfirmCustom}
        />
      )}
    </section>
  );
}
