import { useCallback, useEffect, useRef, useState } from 'react';
import { ConvertControls } from './components/ConvertControls';
import { PhotoDropzone } from './components/PhotoDropzone';
import { PixelStage } from './components/PixelStage';
import { StudioHeader } from './components/StudioHeader';
import {
  ApiClientError,
  convertImage,
  fetchHealth,
  fetchPalettes,
  getBundledPalettes,
  resolveInitialApiMode,
} from './lib/api';
import { COPY } from './lib/i18n';
import {
  clampMaxColorsForPalette,
  createDefaultParams,
  isValidGridSize,
  normalizeParamsForPreset,
  validateImageFile,
} from './lib/presets';
import type {
  ApiMode,
  BadgeTreatment,
  ConvertParams,
  ConvertResult,
  HealthResponse,
  MatteBackdrop,
  PaletteEntry,
  PaletteId,
  PresetId,
  ZoomMode,
} from './lib/types';

export interface AppProps {
  initialMode?: ApiMode;
}

export function App({ initialMode }: AppProps) {
  const [apiMode, setApiMode] = useState<ApiMode>(() => initialMode ?? resolveInitialApiMode());

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [healthTick, setHealthTick] = useState(0);

  const [palettes, setPalettes] = useState<PaletteEntry[]>(() => getBundledPalettes().palettes);

  const [params, setParams] = useState<ConvertParams>(() => createDefaultParams('avatar'));
  const [gridError, setGridError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [originalUrl, setOriginalUrl] = useState<string | null>(null);
  const [fileDimensions, setFileDimensions] = useState<{ width: number; height: number } | null>(
    null,
  );
  const [fileError, setFileError] = useState<string | null>(null);

  const [result, setResult] = useState<ConvertResult | null>(null);
  const [invalidated, setInvalidated] = useState(false);
  const [isConverting, setIsConverting] = useState(false);
  const [convertError, setConvertError] = useState<ApiClientError | null>(null);

  const [zoom, setZoom] = useState<ZoomMode>('fit');
  const [matte, setMatte] = useState<MatteBackdrop>('cream');
  const [badge, setBadge] = useState<BadgeTreatment>('parchment');

  const requestIdRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const copy = COPY;

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    if (!originalUrl) return;
    return () => {
      URL.revokeObjectURL(originalUrl);
    };
  }, [originalUrl]);

  useEffect(() => {
    const controller = new AbortController();
    setHealthLoading(apiMode === 'live');
    setHealthError(null);
    fetchHealth(apiMode, controller.signal)
      .then((res) => {
        setHealth(res);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setHealth(null);
        setHealthError(err instanceof Error ? err.message : 'Offline');
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setHealthLoading(false);
        }
      });

    fetchPalettes(apiMode, controller.signal)
      .then((res) => {
        setPalettes(res.palettes);
      })
      .catch(() => {
        setPalettes(getBundledPalettes().palettes);
      });

    return () => controller.abort();
  }, [apiMode, healthTick]);

  const invalidateConversion = useCallback(() => {
    abortRef.current?.abort();
    requestIdRef.current += 1;
    setIsConverting(false);
    setConvertError(null);
    setResult((prev) => {
      if (prev) setInvalidated(true);
      return null;
    });
  }, []);

  const handleModeChange = (next: ApiMode) => {
    if (next === apiMode) return;
    invalidateConversion();
    setApiMode(next);
  };

  const handleSelectFile = (chosen: File) => {
    const check = validateImageFile(chosen);
    if (!check.ok) {
      setFileError(
        check.code === 'too_large'
          ? copy.fileTooLarge
          : check.code === 'unsupported_media'
            ? copy.fileUnsupported
            : copy.fileEmpty,
      );
      return;
    }
    invalidateConversion();
    setFileError(null);
    setFile(chosen);
    setFileDimensions(null);
    const nextUrl = URL.createObjectURL(chosen);
    setOriginalUrl(nextUrl);

    const img = new Image();
    img.onload = () => {
      setFileDimensions({ width: img.naturalWidth, height: img.naturalHeight });
    };
    img.src = nextUrl;
  };

  const handleClearFile = () => {
    invalidateConversion();
    setFile(null);
    setOriginalUrl(null);
    setFileDimensions(null);
    setFileError(null);
  };

  const handlePresetChange = (preset: PresetId) => {
    invalidateConversion();
    setGridError(null);
    setParams((prev) => normalizeParamsForPreset(preset, prev, palettes));
    setZoom('fit');
  };

  const handleParamsChange = (patch: Partial<ConvertParams>) => {
    invalidateConversion();
    setParams((prev) => ({ ...prev, ...patch }));
  };

  const handlePaletteChange = (paletteId: PaletteId) => {
    invalidateConversion();
    setParams((prev) => ({
      ...prev,
      palette_id: paletteId,
      max_colors: clampMaxColorsForPalette(prev.preset, paletteId, prev.max_colors, palettes),
    }));
  };

  const handleConvert = async () => {
    if (!file || gridError || !isValidGridSize(params.grid_size)) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const reqId = requestIdRef.current + 1;
    requestIdRef.current = reqId;

    setIsConverting(true);
    setConvertError(null);
    setInvalidated(false);

    try {
      const next = await convertImage(apiMode, file, params, controller.signal);
      if (requestIdRef.current !== reqId) return;
      setResult(next);
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;
      if (requestIdRef.current !== reqId) return;
      setResult(null);
      setConvertError(
        err instanceof ApiClientError
          ? err
          : new ApiClientError({
              code: 'invariant_failed',
              message: err instanceof Error ? err.message : 'Conversion failed.',
              field: null,
              status: 500,
            }),
      );
    } finally {
      if (requestIdRef.current === reqId) {
        setIsConverting(false);
      }
    }
  };

  return (
    <div className="flex min-h-dvh flex-col bg-[var(--surface-cream)] text-[var(--ink-midnight)]">
      <StudioHeader
        copy={copy}
        apiMode={apiMode}
        onApiModeChange={handleModeChange}
        health={health}
        healthError={healthError}
        healthLoading={healthLoading}
        onRetryHealth={() => setHealthTick((n) => n + 1)}
      />

      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-3 px-3 py-3 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:px-6 sm:py-4">
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-[minmax(0,1fr)_340px] lg:items-start">
          <div className="min-w-0 space-y-3">
            <section
              aria-label="Source image upload"
              className="border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-3 sm:p-4"
            >
              <PhotoDropzone
                copy={copy}
                file={file}
                fileDimensions={fileDimensions}
                fileError={fileError}
                onSelectFile={handleSelectFile}
                onClearFile={handleClearFile}
              />
            </section>

            <PixelStage
              copy={copy}
              apiMode={apiMode}
              originalUrl={originalUrl}
              fileDimensions={fileDimensions}
              framing={params.framing}
              result={result}
              invalidated={invalidated}
              isConverting={isConverting}
              error={convertError}
              zoom={zoom}
              matte={matte}
              badge={badge}
              onZoomChange={setZoom}
              onMatteChange={setMatte}
              onBadgeChange={setBadge}
              onRetry={handleConvert}
              onSwitchToMock={() => handleModeChange('mock')}
            />
          </div>

          <section
            aria-label="Conversion controls"
            className="border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-4"
          >
            <ConvertControls
              copy={copy}
              params={params}
              palettes={palettes}
              health={health}
              apiMode={apiMode}
              hasFile={Boolean(file)}
              gridError={gridError}
              isConverting={isConverting}
              onPresetChange={handlePresetChange}
              onParamsChange={handleParamsChange}
              onPaletteChange={handlePaletteChange}
              onGridErrorChange={setGridError}
              onConvert={handleConvert}
            />
          </section>
        </div>
      </main>
    </div>
  );
}
