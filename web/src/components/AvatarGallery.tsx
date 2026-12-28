import type { ApiClientError } from '../lib/api';
import { cn } from '../lib/cn';
import { formatPaletteLabel, type CopyBundle } from '../lib/i18n';
import { parseGridSize } from '../lib/presets';
import type { ApiMode, BadgeTreatment, PredefinedAvatar } from '../lib/types';

interface AvatarGalleryProps {
  copy: CopyBundle;
  apiMode: ApiMode;
  avatars: PredefinedAvatar[];
  loading: boolean;
  error: ApiClientError | null;
  selectedId: string | null;
  badge: BadgeTreatment;
  onSelectId: (id: string) => void;
  onBadgeChange: (badge: BadgeTreatment) => void;
  onRetry: () => void;
  onSwitchToConvert: () => void;
  onSwitchToMock: () => void;
  onConfirmPredefined: (avatar: PredefinedAvatar) => void;
}

export function AvatarGallery({
  copy,
  apiMode,
  avatars,
  loading,
  error,
  selectedId,
  badge,
  onSelectId,
  onBadgeChange,
  onRetry,
  onSwitchToConvert,
  onSwitchToMock,
  onConfirmPredefined,
}: AvatarGalleryProps) {
  const selectedAvatar = avatars.find((item) => item.id === selectedId) ?? null;

  return (
    <section
      aria-label={copy.galleryHeading}
      aria-busy={loading}
      className="space-y-4"
    >
      <div className="flex flex-col gap-1">
        <h2 className="text-lg font-bold text-[var(--ink-midnight)]">
          {copy.galleryHeading}
        </h2>
        <p className="text-pretty text-sm text-[var(--ink-muted)]">{copy.galleryHint}</p>
      </div>

      {loading && (
        <div
          role="status"
          aria-live="polite"
          className="border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-4 text-sm font-semibold text-[var(--ink-midnight)]"
        >
          {copy.galleryLoading}
        </div>
      )}

      {!loading && error && (
        <div
          role="alert"
          className="space-y-3 border-2 border-[var(--status-error)] bg-[var(--surface-linen)] p-4"
        >
          <p className="text-sm font-bold text-[var(--status-error)]">{error.message}</p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={onRetry}
              className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-4 text-sm font-bold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
            >
              {copy.retryAction}
            </button>
            {apiMode === 'live' && (
              <button
                type="button"
                onClick={onSwitchToMock}
                className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-4 text-sm font-semibold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
              >
                {copy.switchToMock}
              </button>
            )}
          </div>
        </div>
      )}

      {!loading && !error && avatars.length === 0 && (
        <div className="space-y-3 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-6 text-center">
          <p className="text-base font-bold text-[var(--ink-midnight)]">
            {copy.galleryEmptyTitle}
          </p>
          <p className="text-pretty text-sm text-[var(--ink-muted)]">
            {copy.galleryEmptyBody}
          </p>
          <button
            type="button"
            onClick={onSwitchToConvert}
            className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-4 text-sm font-bold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
          >
            {copy.galleryEmptyAction}
          </button>
        </div>
      )}

      {!loading && !error && avatars.length > 0 && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
          <fieldset className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <legend className="sr-only">{copy.galleryHeading}</legend>
            {avatars.map((avatar) => {
              const size = parseGridSize(avatar.grid_size);
              const cardScale = size.width === 48 ? 2 : 3;
              const px = size.width * cardScale;
              const isSelected = avatar.id === selectedId;
              const nameId = `avatar-name-${avatar.id}`;
              const metaId = `avatar-meta-${avatar.id}`;
              return (
                <div key={avatar.id} className="relative">
                  <input
                    id={`avatar-radio-${avatar.id}`}
                    type="radio"
                    name="predefined-avatar"
                    value={avatar.id}
                    checked={isSelected}
                    aria-labelledby={nameId}
                    aria-describedby={metaId}
                    onChange={() => onSelectId(avatar.id)}
                    className="peer sr-only"
                  />
                  <label
                    htmlFor={`avatar-radio-${avatar.id}`}
                    className={cn(
                      'flex h-full min-h-11 cursor-pointer flex-col items-start gap-2 border-2 border-[var(--ink-midnight)] p-3 text-start peer-focus-visible:outline-none peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--ink-midnight)] peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-[var(--surface-cream)]',
                      isSelected
                        ? 'pixel-shadow-sm bg-[var(--accent-gold-soft)]'
                        : 'bg-[var(--surface-cream)] hover:bg-[var(--surface-linen)]',
                    )}
                  >
                    <div className="flex w-full items-center justify-center border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-2">
                      <img
                        src={avatar.asset_url}
                        alt=""
                        width={px}
                        height={px}
                        style={{ width: `${px}px`, height: `${px}px` }}
                        className="pixel-art max-w-none"
                      />
                    </div>
                    <div className="w-full min-w-0">
                      <div className="flex items-center justify-between gap-2">
                        <span
                          id={nameId}
                          className="truncate text-sm font-bold text-[var(--ink-midnight)]"
                        >
                          {avatar.name}
                        </span>
                        {isSelected && (
                          <span
                            aria-hidden="true"
                            className="font-pixel-badge shrink-0 border border-[var(--ink-midnight)] bg-[var(--ink-midnight)] px-1.5 py-0.5 text-[10px] font-bold text-[var(--surface-cream)]"
                          >
                            {copy.gallerySelected}
                          </span>
                        )}
                      </div>
                      <p
                        id={metaId}
                        className="font-pixel-badge tabular-nums flex flex-wrap gap-x-2 text-xs text-[var(--ink-muted)]"
                      >
                        <span>{avatar.grid_size}</span>
                        <span>{formatPaletteLabel(avatar.palette)}</span>
                      </p>
                    </div>
                  </label>
                </div>
              );
            })}
          </fieldset>

          <aside
            aria-label="Selected avatar preview"
            className="pixel-shadow flex flex-col justify-between gap-4 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] p-4"
          >
            {selectedAvatar ? (
              <>
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-base font-bold text-[var(--ink-midnight)]">
                      {selectedAvatar.name}
                    </h3>
                    <span className="font-pixel-badge tabular-nums text-xs text-[var(--ink-muted)]">
                      {selectedAvatar.grid_size}
                    </span>
                  </div>

                  <div className="flex items-center justify-center border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-4">
                    <div
                      className={cn(
                        'flex size-36 items-center justify-center overflow-hidden rounded-full border-2 border-[var(--ink-midnight)]',
                        badge === 'parchment' ? 'bg-[var(--surface-cream)]' : 'checker-cream',
                      )}
                    >
                      <img
                        src={selectedAvatar.asset_url}
                        alt={`${selectedAvatar.name} circle preview`}
                        width={parseGridSize(selectedAvatar.grid_size).width * 2}
                        height={parseGridSize(selectedAvatar.grid_size).height * 2}
                        style={{
                          width: `${parseGridSize(selectedAvatar.grid_size).width * 2}px`,
                          height: `${parseGridSize(selectedAvatar.grid_size).height * 2}px`,
                        }}
                        className="pixel-art max-w-none"
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-[var(--ink-muted)]">
                      {copy.badgeToggleLabel}
                    </span>
                    <div
                      className="inline-flex gap-1.5"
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

                  <p className="text-pretty text-xs text-[var(--ink-muted)]">
                    {copy.galleryNoUploadNote}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => onConfirmPredefined(selectedAvatar)}
                  className="pixel-press pixel-shadow-sm min-h-12 w-full border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-4 text-sm font-bold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
                >
                  {copy.useAvatar}
                </button>
              </>
            ) : (
              <p className="text-sm text-[var(--ink-muted)]">{copy.galleryHint}</p>
            )}
          </aside>
        </div>
      )}
    </section>
  );
}
