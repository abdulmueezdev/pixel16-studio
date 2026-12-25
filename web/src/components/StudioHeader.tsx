import { cn } from '../lib/cn';
import type { CopyBundle } from '../lib/i18n';
import type { ApiMode, HealthResponse, LocaleId } from '../lib/types';

interface StudioHeaderProps {
  copy: CopyBundle;
  locale: LocaleId;
  onLocaleChange: (locale: LocaleId) => void;
  apiMode: ApiMode;
  onApiModeChange: (mode: ApiMode) => void;
  health: HealthResponse | null;
  healthError: string | null;
  healthLoading: boolean;
  onRetryHealth: () => void;
}

const LOCALE_OPTIONS: { id: LocaleId; label: string; lang: string }[] = [
  { id: 'en', label: 'EN', lang: 'en' },
  { id: 'ur-Latn', label: 'Roman', lang: 'ur-Latn' },
  { id: 'ur', label: 'اردو', lang: 'ur' },
];

export function StudioHeader({
  copy,
  locale,
  onLocaleChange,
  apiMode,
  onApiModeChange,
  health,
  healthError,
  healthLoading,
  onRetryHealth,
}: StudioHeaderProps) {
  return (
    <header className="border-b-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)]">
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-3 px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <div
            className="flex size-11 shrink-0 items-center justify-center border-2 border-[var(--ink-midnight)] bg-[var(--ink-midnight)]"
            aria-hidden="true"
          >
            <svg viewBox="0 0 16 16" className="pixel-art size-7" aria-hidden="true">
              <rect x="7" y="1" width="2" height="2" fill="#F7F3EA" />
              <rect x="5" y="3" width="6" height="2" fill="#D58935" />
              <rect x="4" y="5" width="8" height="6" fill="#F7BF45" />
              <rect x="6" y="6" width="4" height="4" fill="#FFE39A" />
              <rect x="5" y="11" width="6" height="2" fill="#D58935" />
              <rect x="6" y="13" width="4" height="1" fill="#F7F3EA" />
            </svg>
          </div>
          <div className="min-w-0">
            <h1 className="text-balance text-xl font-bold leading-tight text-[var(--ink-midnight)] sm:text-2xl">
              {copy.appTitle}
            </h1>
            <p className="text-pretty text-sm text-[var(--ink-muted)]">
              {copy.appSubtitle}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            className="inline-flex border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)]"
            role="group"
            aria-label="Language"
          >
            {LOCALE_OPTIONS.map((opt) => {
              const active = locale === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  lang={opt.lang}
                  aria-pressed={active}
                  onClick={() => onLocaleChange(opt.id)}
                  className={cn(
                    'min-h-11 min-w-11 px-2.5 text-sm font-semibold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                    active
                      ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                      : 'text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                  )}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>

          <div
            className="inline-flex border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)]"
            role="group"
            aria-label="API mode"
          >
            <button
              type="button"
              aria-pressed={apiMode === 'mock'}
              onClick={() => onApiModeChange('mock')}
              className={cn(
                'min-h-11 px-3 text-sm font-semibold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                apiMode === 'mock'
                  ? 'bg-[var(--accent-gold)] text-[var(--ink-midnight)]'
                  : 'text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
              )}
            >
              {copy.modeMock}
            </button>
            <button
              type="button"
              aria-pressed={apiMode === 'live'}
              onClick={() => onApiModeChange('live')}
              className={cn(
                'min-h-11 px-3 text-sm font-semibold focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                apiMode === 'live'
                  ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                  : 'text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
              )}
            >
              {copy.modeLive}
            </button>
          </div>
        </div>
      </div>

      {apiMode === 'mock' && (
        <div
          role="status"
          className="border-t-2 border-[var(--ink-midnight)] bg-[var(--accent-gold-soft)] px-4 py-2 text-sm text-[var(--ink-midnight)] sm:px-6"
        >
          <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-2">
            <span className="font-pixel-badge inline-block border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-2 py-0.5 text-xs font-bold">
              {copy.mockBadge}
            </span>
            <span className="text-pretty text-xs sm:text-sm">
              {copy.mockSampleNotice}
            </span>
          </div>
        </div>
      )}

      {apiMode === 'live' && healthLoading && (
        <div
          role="status"
          aria-live="polite"
          className="border-t-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] px-4 py-2 text-xs text-[var(--ink-muted)] sm:px-6"
        >
          <div className="mx-auto w-full max-w-6xl">Checking /api/v1/health...</div>
        </div>
      )}

      {apiMode === 'live' && !healthLoading && healthError && (
        <div
          role="alert"
          className="border-t-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] px-4 py-2.5 sm:px-6"
        >
          <div className="mx-auto flex w-full max-w-6xl flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div className="text-sm text-[var(--status-error)]">
              <strong className="font-bold">{copy.healthUnavailable}:</strong>{' '}
              <span>{copy.offlineBanner}</span>{' '}
              <span className="font-pixel-badge text-xs text-[var(--ink-muted)]">
                ({healthError})
              </span>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={onRetryHealth}
                className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-linen)]"
              >
                {copy.retryLive}
              </button>
              <button
                type="button"
                onClick={() => onApiModeChange('mock')}
                className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-3 text-sm font-bold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-linen)]"
              >
                {copy.switchToMock}
              </button>
            </div>
          </div>
        </div>
      )}

      {apiMode === 'live' && !healthLoading && !healthError && health && (
        <div
          role="status"
          className="border-t-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] px-4 py-1.5 sm:px-6"
        >
          <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-2 text-xs font-semibold">
            <span
              data-testid="health-status"
              className="font-pixel-badge border-2 border-[var(--status-pass)] bg-[var(--status-pass)] px-2 py-0.5 font-bold text-[var(--surface-cream)]"
            >
              {copy.healthReady}
            </span>
            <CapabilityChip
              testId="health-cap-yunet"
              label={copy.capYunet}
              active={health.yunet}
              activeText={copy.capActive}
              inactiveText={copy.capInactive}
            />
            <CapabilityChip
              testId="health-cap-cutout"
              label={copy.capCutout}
              active={health.cutout}
              activeText={copy.capActive}
              inactiveText={copy.capInactive}
            />
            <CapabilityChip
              testId="health-cap-v2"
              label={copy.capV2}
              active={health.nafnet_student_v2}
              activeText={copy.capActive}
              inactiveText={copy.capInactive}
            />
          </div>
        </div>
      )}
    </header>
  );
}

interface CapabilityChipProps {
  testId: string;
  label: string;
  active: boolean;
  activeText: string;
  inactiveText: string;
}

function CapabilityChip({
  testId,
  label,
  active,
  activeText,
  inactiveText,
}: CapabilityChipProps) {
  return (
    <span
      data-testid={testId}
      data-active={String(active)}
      className={cn(
        'font-pixel-badge tabular-nums border-2 px-2 py-0.5 font-bold',
        active
          ? 'border-[var(--status-pass)] bg-[var(--surface-cream)] text-[var(--status-pass)]'
          : 'border-[var(--ink-midnight)] bg-[var(--surface-linen)] text-[var(--ink-muted)]',
      )}
    >
      {label}: {active ? activeText : inactiveText}
    </span>
  );
}
