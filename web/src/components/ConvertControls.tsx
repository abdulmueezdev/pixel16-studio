import { Switch } from '@base-ui/react/switch';
import { cn } from '../lib/cn';
import type { CopyBundle } from '../lib/i18n';
import { isRestrictedPalette, PRESET_SPECS, SCALE_FACTORS } from '../lib/presets';
import type {
  ApiMode,
  ConvertParams,
  HealthResponse,
  LockedPaletteId,
  PaletteEntry,
  PaletteId,
  PresetId,
} from '../lib/types';

interface ConvertControlsProps {
  copy: CopyBundle;
  params: ConvertParams;
  palettes: PaletteEntry[];
  health?: HealthResponse | null;
  apiMode?: ApiMode;
  hasFile: boolean;
  isConverting: boolean;
  onPresetChange: (preset: PresetId) => void;
  onParamsChange: (patch: Partial<ConvertParams>) => void;
  onPaletteChange: (paletteId: PaletteId) => void;
  onConvert: () => void;
}

function getLockedSwatches(
  palettes: PaletteEntry[],
  paletteId: PaletteId,
): string[] {
  if (paletteId === 'Adaptive Oklab K-Means') return [];
  return palettes.find((entry) => entry.id === (paletteId as LockedPaletteId))?.colors ?? [];
}

export function ConvertControls({
  copy,
  params,
  palettes,
  health,
  apiMode,
  hasFile,
  isConverting,
  onPresetChange,
  onParamsChange,
  onPaletteChange,
  onConvert,
}: ConvertControlsProps) {
  const spec = PRESET_SPECS[params.preset];
  const colorRange = spec.maxColorsRange(params.palette_id);
  const activeSwatches = getLockedSwatches(palettes, params.palette_id);
  const paletteOptions: PaletteId[] = [
    ...palettes.map((entry) => entry.id),
    'Adaptive Oklab K-Means',
  ];
  const isDitherLocked = spec.ditherSteps.length === 1;
  const isOutlineLocked = spec.allowedOutlines.length === 1;
  const pointer = copy.dir === 'rtl' ? '◀' : '▶';
  const faceCropHint = !spec.allowFaceCrop
    ? copy.faceCropLocked
    : apiMode === 'live' && health?.yunet
      ? `${copy.capYunet}: ${copy.capActive}`
      : undefined;
  const removeBgHint = !spec.allowRemoveBg
    ? copy.removeBgLockedScene
    : apiMode === 'live' && health?.cutout
      ? `${copy.capCutout}: ${copy.capActive}`
      : undefined;
  const avatarGridLabels: Partial<Record<string, string>> = {
    '32x32': copy.avatarGrid32,
    '48x48': copy.avatarGrid48,
    '64x64': copy.avatarGrid64,
  };

  const presetLabels: Record<PresetId, string> = {
    avatar: copy.presetAvatar,
    icon: copy.presetIcon,
    scene: copy.presetScene,
  };

  return (
    <div className="space-y-4">
      <fieldset className="space-y-2">
        <legend className="text-sm font-bold text-[var(--ink-midnight)]">
          {copy.presetLabel}
        </legend>
        <div className="grid grid-cols-3 gap-2">
          {(['avatar', 'icon', 'scene'] as const).map((presetId) => {
            const active = params.preset === presetId;
            return (
              <button
                key={presetId}
                type="button"
                aria-pressed={active}
                onClick={() => onPresetChange(presetId)}
                className={cn(
                  'pixel-press min-h-11 border-2 border-[var(--ink-midnight)] px-2 text-xs font-bold sm:text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                  active
                    ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                    : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                )}
              >
                {presetLabels[presetId]}
              </button>
            );
          })}
        </div>
      </fieldset>

      <fieldset className="space-y-2">
        <legend className="text-sm font-bold text-[var(--ink-midnight)]">
          {copy.gridLabel}
        </legend>
        <div
          className={
            params.preset === 'avatar' ? 'grid grid-cols-1 gap-2' : 'flex flex-wrap gap-2'
          }
        >
          {spec.grids.map((grid) => {
            const active = params.grid_size === grid;
            const label = params.preset === 'avatar' ? (avatarGridLabels[grid] ?? grid) : grid;
            return (
              <button
                key={grid}
                type="button"
                aria-pressed={active}
                onClick={() => onParamsChange({ grid_size: grid })}
                className={cn(
                  'min-h-11 border-2 border-[var(--ink-midnight)] px-3 text-sm font-semibold tabular-nums focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                  params.preset === 'avatar' ? 'text-start' : 'min-w-20',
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
      </fieldset>

      <div className="space-y-2">
        <label
          htmlFor="palette-select"
          className="block text-sm font-bold text-[var(--ink-midnight)]"
        >
          {copy.paletteLabel}
        </label>
        {params.preset === 'avatar' && (
          <div
            className="grid grid-cols-2 gap-2"
            role="group"
            aria-label={`${copy.paletteLabel} quick select`}
          >
            {(
              [
                ['Adaptive Oklab K-Means', copy.adaptiveShort, 'palette-quick-adaptive'],
                ['DuoKhata-32', 'DuoKhata-32', 'palette-quick-duokhata'],
              ] as const
            ).map(([id, text, testId]) => {
              const active = params.palette_id === id;
              return (
                <button
                  key={id}
                  type="button"
                  data-testid={testId}
                  aria-pressed={active}
                  onClick={() => onPaletteChange(id)}
                  className={cn(
                    'min-h-11 border-2 border-[var(--ink-midnight)] px-2 text-xs font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                    active
                      ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                      : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                  )}
                >
                  {text}
                </button>
              );
            })}
          </div>
        )}
        <select
          id="palette-select"
          value={params.palette_id}
          onChange={(e) => onPaletteChange(e.target.value as PaletteId)}
          aria-describedby="palette-constraint"
          className="min-h-11 w-full border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]"
        >
          {paletteOptions.map((paletteId) => {
            const restricted = isRestrictedPalette(paletteId);
            const presetDisabled = !spec.palettes.includes(paletteId);
            const disabled = restricted || presetDisabled;
            const label =
              paletteId === 'Adaptive Oklab K-Means' ? copy.adaptiveLabel : paletteId;
            const tag = restricted
              ? copy.paletteRestrictedTag
              : presetDisabled
                ? copy.paletteDisabledTag
                : null;
            return (
              <option key={paletteId} value={paletteId} disabled={disabled}>
                {label}
                {tag ? ` (${tag})` : ''}
              </option>
            );
          })}
        </select>

        <p id="palette-constraint" className="text-pretty text-xs text-[var(--ink-muted)]">
          {params.preset === 'icon' ? copy.paletteLockedIcon : copy.paletteRestrictedNote}
        </p>

        {activeSwatches.length > 0 && (
          <div
            className="grid grid-cols-8 gap-0.5 border-2 border-[var(--ink-midnight)] bg-[var(--ink-midnight)] p-0.5 sm:grid-cols-16"
            aria-label={`${params.palette_id} swatches`}
          >
            {activeSwatches.map((hex) => (
              <span
                key={hex}
                title={hex}
                className="block aspect-square w-full"
                style={{ backgroundColor: hex }}
              />
            ))}
          </div>
        )}
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center justify-between gap-2">
          <label
            htmlFor="max-colors-range"
            className="text-sm font-bold text-[var(--ink-midnight)]"
          >
            {copy.maxColorsLabel}
          </label>
          <span className="font-pixel-badge tabular-nums border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] px-2 py-0.5 text-xs font-bold">
            {params.max_colors} ({colorRange.min}-{colorRange.max})
          </span>
        </div>
        <input
          id="max-colors-range"
          type="range"
          min={colorRange.min}
          max={colorRange.max}
          step={1}
          value={params.max_colors}
          onChange={(e) => onParamsChange({ max_colors: Number(e.target.value) })}
          className="min-h-11 w-full cursor-pointer accent-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
        />
      </div>

      <div className="space-y-2 border-t-2 border-[var(--ink-midnight)] pt-3">
        <SwitchRow
          id="face-crop-switch"
          label={copy.faceCropLabel}
          hint={faceCropHint}
          checked={params.face_crop}
          disabled={!spec.allowFaceCrop}
          onCheckedChange={(checked) => onParamsChange({ face_crop: checked })}
        />
        <SwitchRow
          id="remove-bg-switch"
          label={copy.removeBgLabel}
          hint={removeBgHint}
          checked={params.remove_bg}
          disabled={!spec.allowRemoveBg}
          onCheckedChange={(checked) => onParamsChange({ remove_bg: checked })}
        />
        <SwitchRow
          id="sel-out-switch"
          label={copy.selOutLabel}
          hint={
            params.preset === 'icon'
              ? copy.selOutLockedIcon
              : params.preset === 'scene'
                ? copy.selOutLockedScene
                : undefined
          }
          checked={params.outline_mode === 'sel-out'}
          disabled={isOutlineLocked}
          onCheckedChange={(checked) =>
            onParamsChange({ outline_mode: checked ? 'sel-out' : 'none' })
          }
        />
      </div>

      <div className="space-y-1.5 border-t-2 border-[var(--ink-midnight)] pt-3">
        <div className="flex items-center justify-between gap-2">
          <label
            htmlFor="dither-range"
            className="text-sm font-bold text-[var(--ink-midnight)]"
          >
            {copy.ditherLabel}
          </label>
          <span className="font-pixel-badge tabular-nums border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] px-2 py-0.5 text-xs font-bold">
            {Math.round(params.dither_strength * 100)}%
          </span>
        </div>
        <input
          id="dither-range"
          type="range"
          min={0}
          max={spec.ditherSteps.length - 1}
          step={1}
          disabled={isDitherLocked}
          aria-describedby={isDitherLocked ? 'dither-hint' : undefined}
          value={Math.max(0, spec.ditherSteps.indexOf(params.dither_strength))}
          onChange={(e) => {
            const idx = Number(e.target.value);
            onParamsChange({ dither_strength: spec.ditherSteps[idx] ?? 0 });
          }}
          className="min-h-11 w-full cursor-pointer accent-[var(--ink-midnight)] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
        />
        {isDitherLocked && (
          <p id="dither-hint" className="text-xs text-[var(--ink-muted)]">
            {copy.ditherLocked}
          </p>
        )}
      </div>

      <fieldset className="space-y-2">
        <legend className="text-sm font-bold text-[var(--ink-midnight)]">
          {copy.scaleLabel}
        </legend>
        <div className="grid grid-cols-3 gap-2">
          {SCALE_FACTORS.map((scale) => {
            const active = params.scale_factor === scale;
            return (
              <button
                key={scale}
                type="button"
                aria-pressed={active}
                onClick={() => onParamsChange({ scale_factor: scale })}
                className={cn(
                  'min-h-11 border-2 border-[var(--ink-midnight)] text-sm font-semibold tabular-nums focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                  active
                    ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                    : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                )}
              >
                {scale}x
              </button>
            );
          })}
        </div>
      </fieldset>

      <div className="space-y-1.5 pt-1">
        <button
          type="button"
          onClick={onConvert}
          disabled={!hasFile || isConverting}
          aria-describedby={!hasFile ? 'convert-disabled-reason' : undefined}
          className={cn(
            'pixel-press pixel-shadow-sm flex min-h-12 w-full items-center justify-center gap-2 border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-4 text-sm font-bold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
            'disabled:cursor-not-allowed disabled:bg-[var(--surface-linen)] disabled:text-[var(--ink-muted)] disabled:shadow-none',
          )}
        >
          <span aria-hidden="true">{pointer}</span>
          <span>{isConverting ? copy.converting : copy.convertButton}</span>
        </button>
        {!hasFile && (
          <p id="convert-disabled-reason" className="text-xs text-[var(--ink-muted)]">
            {copy.needPhotoHint}
          </p>
        )}
      </div>
    </div>
  );
}

interface SwitchRowProps {
  id: string;
  label: string;
  hint?: string;
  checked: boolean;
  disabled: boolean;
  onCheckedChange: (checked: boolean) => void;
}

function SwitchRow({
  id,
  label,
  hint,
  checked,
  disabled,
  onCheckedChange,
}: SwitchRowProps) {
  const hintId = hint ? `${id}-hint` : undefined;
  return (
    <div className="flex items-start justify-between gap-3 py-1">
      <div className="min-w-0">
        <label
          htmlFor={id}
          className={cn(
            'block cursor-pointer text-sm font-semibold',
            disabled ? 'text-[var(--ink-muted)]' : 'text-[var(--ink-midnight)]',
          )}
        >
          {label}
        </label>
        {hint && (
          <p id={hintId} className="text-xs text-[var(--ink-muted)]">
            {hint}
          </p>
        )}
      </div>
      <Switch.Root
        id={id}
        checked={checked}
        disabled={disabled}
        aria-describedby={hintId}
        onCheckedChange={onCheckedChange}
        className={cn(
          'relative inline-flex h-11 w-16 shrink-0 items-center border-2 border-[var(--ink-midnight)] p-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
          checked ? 'bg-[var(--ink-midnight)]' : 'bg-[var(--surface-linen)]',
          disabled && 'cursor-not-allowed opacity-50',
        )}
      >
        <Switch.Thumb
          className={cn(
            'block size-7 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] pixel-surface-transition',
            checked && 'translate-x-5 rtl:-translate-x-5',
          )}
        />
      </Switch.Root>
    </div>
  );
}
