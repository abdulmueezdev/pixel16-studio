import { DirectionProvider } from '@base-ui/react/direction-provider';
import { Tabs } from '@base-ui/react/tabs';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AvatarGallery } from './components/AvatarGallery';
import { ConvertControls } from './components/ConvertControls';
import { PhotoDropzone } from './components/PhotoDropzone';
import { PixelStage } from './components/PixelStage';
import { RegistrationReceipt } from './components/RegistrationReceipt';
import { StudioHeader } from './components/StudioHeader';
import {
  ApiClientError,
  convertImage,
  fetchHealth,
  fetchPalettes,
  fetchPredefinedAvatars,
  getBundledPalettes,
  resolveInitialApiMode,
} from './lib/api';
import { cn } from './lib/cn';
import { COPY } from './lib/i18n';
import {
  clampMaxColorsForPalette,
  createDefaultParams,
  isRestrictedPalette,
  normalizeParamsForPreset,
  validateImageFile,
} from './lib/presets';
import type {
  ApiMode,
  BadgeTreatment,
  ConvertParams,
  ConvertResult,
  HealthResponse,
  LocaleId,
  MatteBackdrop,
  PaletteEntry,
  PaletteId,
  PredefinedAvatar,
  PresetId,
  RegistrationPayload,
  ZoomFactor,
} from './lib/types';

export interface AppProps {
  initialMode?: ApiMode;
  onConfirmAvatar?: (payload: RegistrationPayload) => void;
}

export function App({ initialMode, onConfirmAvatar }: AppProps) {
  const [locale, setLocale] = useState<LocaleId>('en');
  const [apiMode, setApiMode] = useState<ApiMode>(() => initialMode ?? resolveInitialApiMode());
  const [activeTab, setActiveTab] = useState<'convert' | 'gallery'>('convert');

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [healthTick, setHealthTick] = useState(0);

  const [palettes, setPalettes] = useState<PaletteEntry[]>(() => getBundledPalettes().palettes);

  const [avatars, setAvatars] = useState<PredefinedAvatar[]>([]);
  const [galleryLoading, setGalleryLoading] = useState(false);
  const [galleryError, setGalleryError] = useState<ApiClientError | null>(null);
  const [galleryTick, setGalleryTick] = useState(0);
  const [selectedAvatarId, setSelectedAvatarId] = useState<string | null>(null);

  const [params, setParams] = useState<ConvertParams>(() => createDefaultParams('avatar'));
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

  const [zoom, setZoom] = useState<ZoomFactor>(4);
  const [matte, setMatte] = useState<MatteBackdrop>('cream');
  const [badge, setBadge] = useState<BadgeTreatment>('parchment');
  const [confirmed, setConfirmed] = useState<RegistrationPayload | null>(null);

  const requestIdRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const copy = COPY[locale];

  useEffect(() => {
    document.documentElement.lang = copy.lang;
    document.documentElement.dir = copy.dir;
  }, [copy.dir, copy.lang]);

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

  useEffect(() => {
    const controller = new AbortController();
    setGalleryLoading(true);
    setGalleryError(null);
    fetchPredefinedAvatars(apiMode, controller.signal)
      .then((res) => {
        setAvatars(res.avatars);
        setSelectedAvatarId((prev) =>
          prev && res.avatars.some((item) => item.id === prev)
            ? prev
            : (res.avatars[0]?.id ?? null),
        );
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setAvatars([]);
        setGalleryError(
          err instanceof ApiClientError
            ? err
            : new ApiClientError({
                code: 'catalog_unavailable',
                message: err instanceof Error ? err.message : 'Gallery unavailable.',
                field: null,
                status: 500,
              }),
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setGalleryLoading(false);
        }
      });

    return () => controller.abort();
  }, [apiMode, galleryTick]);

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
    setParams((prev) => normalizeParamsForPreset(preset, prev));
    setZoom(preset === 'scene' ? 2 : 4);
  };

  const handleParamsChange = (patch: Partial<ConvertParams>) => {
    invalidateConversion();
    setParams((prev) => ({ ...prev, ...patch }));
  };

  const handlePaletteChange = (paletteId: PaletteId) => {
    if (isRestrictedPalette(paletteId)) return;
    invalidateConversion();
    setParams((prev) => ({
      ...prev,
      palette_id: paletteId,
      max_colors: clampMaxColorsForPalette(prev.preset, paletteId, prev.max_colors),
    }));
  };

  const handleConvert = async () => {
    if (!file) return;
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

  const emitRegistration = (payload: RegistrationPayload) => {
    setConfirmed(payload);
    onConfirmAvatar?.(payload);
    window.dispatchEvent(new CustomEvent('duokhata:avatar-selected', { detail: payload }));
  };

  const handleConfirmCustom = () => {
    if (!result) return;
    const { conversion } = result;
    emitRegistration({
      kind: 'custom',
      preset: conversion.manifest.preset,
      grid_size: conversion.manifest.grid_size,
      palette_id: conversion.manifest.palette_id,
      native_1x_png: conversion.native_1x_png,
      manifest: conversion.manifest,
      telemetry: conversion.telemetry,
      badge,
    });
  };

  const handleConfirmPredefined = (avatar: PredefinedAvatar) => {
    emitRegistration({
      kind: 'predefined',
      avatar_id: avatar.id,
      name: avatar.name,
      grid_size: avatar.grid_size,
      palette: avatar.palette,
      asset_url: avatar.asset_url,
      badge,
    });
  };

  return (
    <DirectionProvider direction={copy.dir}>
      <div
        dir={copy.dir}
        lang={copy.lang}
        className="flex min-h-dvh flex-col bg-[var(--surface-cream)] text-[var(--ink-midnight)]"
      >
        <StudioHeader
          copy={copy}
          locale={locale}
          onLocaleChange={setLocale}
          apiMode={apiMode}
          onApiModeChange={handleModeChange}
          health={health}
          healthError={healthError}
          healthLoading={healthLoading}
          onRetryHealth={() => setHealthTick((n) => n + 1)}
        />

        <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-5 px-4 py-5 pb-[calc(1.25rem+env(safe-area-inset-bottom))] sm:px-6">
          {confirmed && (
            <RegistrationReceipt
              copy={copy}
              payload={confirmed}
              onReset={() => setConfirmed(null)}
            />
          )}

          <Tabs.Root
            value={activeTab}
            onValueChange={(value) => {
              if (value === 'convert' || value === 'gallery') {
                setActiveTab(value);
              }
            }}
            className="flex flex-col gap-5"
          >
            <Tabs.List className="grid grid-cols-2 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] sm:inline-grid sm:w-fit">
              <Tabs.Tab
                value="convert"
                className={cn(
                  'min-h-12 px-4 text-sm font-bold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                  activeTab === 'convert'
                    ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                    : 'text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                )}
              >
                {copy.tabConvert}
              </Tabs.Tab>
              <Tabs.Tab
                value="gallery"
                className={cn(
                  'min-h-12 border-s-2 border-[var(--ink-midnight)] px-4 text-sm font-bold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                  activeTab === 'gallery'
                    ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                    : 'text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                )}
              >
                {copy.tabGallery}
              </Tabs.Tab>
            </Tabs.List>

            <Tabs.Panel value="convert" className="outline-none">
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-[360px_minmax(0,1fr)] lg:items-start">
                <section
                  aria-label="Conversion controls"
                  className="space-y-4 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-4 sm:p-5"
                >
                  <PhotoDropzone
                    copy={copy}
                    file={file}
                    fileDimensions={fileDimensions}
                    fileError={fileError}
                    onSelectFile={handleSelectFile}
                    onClearFile={handleClearFile}
                  />
                  <ConvertControls
                    copy={copy}
                    params={params}
                    palettes={palettes}
                    health={health}
                    apiMode={apiMode}
                    hasFile={Boolean(file)}
                    isConverting={isConverting}
                    onPresetChange={handlePresetChange}
                    onParamsChange={handleParamsChange}
                    onPaletteChange={handlePaletteChange}
                    onConvert={handleConvert}
                  />
                </section>

                <PixelStage
                  copy={copy}
                  apiMode={apiMode}
                  originalUrl={originalUrl}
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
                  onOpenGallery={() => setActiveTab('gallery')}
                  onSwitchToMock={() => handleModeChange('mock')}
                  onConfirmCustom={handleConfirmCustom}
                />
              </div>
            </Tabs.Panel>

            <Tabs.Panel value="gallery" className="outline-none">
              <AvatarGallery
                copy={copy}
                apiMode={apiMode}
                avatars={avatars}
                loading={galleryLoading}
                error={galleryError}
                selectedId={selectedAvatarId}
                badge={badge}
                onSelectId={setSelectedAvatarId}
                onBadgeChange={setBadge}
                onRetry={() => setGalleryTick((n) => n + 1)}
                onSwitchToConvert={() => setActiveTab('convert')}
                onSwitchToMock={() => handleModeChange('mock')}
                onConfirmPredefined={handleConfirmPredefined}
              />
            </Tabs.Panel>
          </Tabs.Root>
        </main>
      </div>
    </DirectionProvider>
  );
}
