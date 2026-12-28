import { Switch } from '@base-ui/react/switch';
import { cn } from '../lib/cn';
import { formatPaletteLabel, formatThemeLabel, type CopyBundle } from '../lib/i18n';
import {
  ALL_PALETTE_IDS,
  FRAMING_MODES,
  PRESET_SPECS,
  SCALE_FACTORS,
  THEME_IDS,
} from '../lib/presets';
import { GridTilePicker } from './GridTilePicker';
import type {
  ApiMode,
  ConvertParams,
  FramingMode,
  HealthResponse,
  PaletteEntry,
  PaletteId,
  PresetId,
  ThemeId,
} from '../lib/types';

interface ConvertControlsProps {
  copy: CopyBundle;
  params: ConvertParams;
  palettes: PaletteEntry[];
  health?: HealthResponse | null;
  apiMode?: ApiMode;
  hasFile: boolean;
  gridError: string | null;
  isConverting: boolean;
  onPresetChange: (preset: PresetId) => void;
  onParamsChange: (patch: Partial<ConvertParams>) => void;
  onPaletteChange: (paletteId: PaletteId) => void;
  onGridErrorChange: (error: string | null) => void;
  onConvert: () => void;
}

function getLockedSwatches(palettes: PaletteEntry[], paletteId: PaletteId): string[] {
  if (paletteId === 'Adaptive Oklab K-Means') return [];
  return palettes.find((entry) => entry.id === paletteId)?.colors ?? [];
}

function paletteTestId(paletteId: PaletteId): string {
  if (paletteId === 'Pixel16-32') return 'palette-option-pixel16';
  if (paletteId === 'Pixel16-Medieval-32') return 'palette-option-medieval';
  if (paletteId === 'Pixel16-DarkFantasy-32') return 'palette-option-darkfantasy';
  return 'palette-option-adaptive';
}

function themeTestId(theme: ThemeId): string {
  return `theme-option-${theme}`;
}

function framingLabel(mode: FramingMode, copy: CopyBundle): string {
  return mode === 'cover' ? copy.framingFill : copy.framingFit;
}

export function ConvertControls({
  copy,
  params,
  palettes,
  health,
  apiMode,
  hasFile,
  gridError,
  isConverting,
  onPresetChange,
  onParamsChange,
  onPaletteChange,
  onGridErrorChange,
  onConvert,
}: ConvertControlsProps) {
  const spec = PRESET_SPECS[params.preset];
  const colorRange = spec.maxColorsRange(params.palette_id, palettes);
  const orderedPaletteIds: readonly PaletteId[] =
    palettes.length === 4 ? palettes.map((entry) => entry.id) : ALL_PALETTE_IDS;
  const activeSwatches = getLockedSwatches(palettes, params.palette_id);
  const showDither = spec.ditherSteps.length > 1;
  const showOutlineToggle = spec.allowedOutlines.length > 1;
  const showSwitches = spec.allowFaceCrop || spec.allowRemoveBg || showOutlineToggle;
  const convertDisabled = !hasFile || isConverting || Boolean(gridError);
  const disabledHint = !hasFile
    ? copy.needPhotoHint
    : gridError
      ? copy.invalidGridHint
      : undefined;

  const faceCropHint =
    apiMode === 'live' && health?.yunet ? `${copy.capYunet}: ${copy.capActive}` : undefined;
  const removeBgHint =
    apiMode === 'live' && health?.cutout ? `${copy.capCutout}: ${copy.capActive}` : undefined;
  const presetLabels: Record<PresetId, string> = {
    avatar: copy.presetAvatar,
    icon: copy.presetIcon,
    scene: copy.presetScene,
  };

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-1">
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

        <GridTilePicker
          copy={copy}
          preset={params.preset}
          grids={spec.grids}
          value={params.grid_size}
          gridError={gridError}
          onChange={(grid) => onParamsChange({ grid_size: grid })}
          onGridErrorChange={onGridErrorChange}
        />

        <fieldset className="space-y-2">
          <legend className="text-sm font-bold text-[var(--ink-midnight)]">
            {copy.themeLabel}
          </legend>
          <div className="grid grid-cols-3 gap-2" role="group" aria-label={copy.themeLabel}>
            {THEME_IDS.map((theme) => {
              const active = params.theme_id === theme;
              return (
                <button
                  key={theme}
                  type="button"
                  data-testid={themeTestId(theme)}
                  aria-pressed={active}
                  onClick={() => onParamsChange({ theme_id: theme })}
                  className={cn(
                    'min-h-11 border-2 border-[var(--ink-midnight)] px-1.5 text-xs font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                    active
                      ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                      : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                  )}
                >
                  {formatThemeLabel(theme)}
                </button>
              );
            })}
          </div>
        </fieldset>

        <fieldset className="space-y-2">
          <legend className="text-sm font-bold text-[var(--ink-midnight)]">
            {copy.paletteLabel}
          </legend>
          <div className="grid grid-cols-2 gap-2" role="group" aria-label={copy.paletteLabel}>
            {orderedPaletteIds.map((paletteId) => {
              const active = params.palette_id === paletteId;
              return (
                <button
                  key={paletteId}
                  type="button"
                  data-testid={paletteTestId(paletteId)}
                  aria-pressed={active}
                  onClick={() => onPaletteChange(paletteId)}
                  className={cn(
                    'min-h-11 border-2 border-[var(--ink-midnight)] px-2 text-xs font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                    active
                      ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                      : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                  )}
                >
                  {formatPaletteLabel(paletteId)}
                </button>
              );
            })}
          </div>

          <p className="text-pretty text-xs text-[var(--ink-muted)]">{copy.paletteNote}</p>

          {activeSwatches.length > 0 && (
            <ul
              className="grid max-h-36 grid-cols-2 gap-1 overflow-y-auto border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-1.5"
              aria-label={`${formatPaletteLabel(params.palette_id)} swatches`}
            >
              {activeSwatches.map((hex) => (
                <li
                  key={hex}
                  className="flex items-center gap-1.5 border border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-1.5 py-0.5"
                >
                  <span
                    aria-hidden="true"
                    className="block size-3.5 shrink-0 border border-[var(--ink-midnight)]"
                    style={{ backgroundColor: hex }}
                  />
                  <span className="font-pixel-badge tabular-nums text-[11px] font-semibold text-[var(--ink-midnight)]">
                    {hex}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </fieldset>
      </div>

      <div className="space-y-4">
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

        {spec.allowFraming && (
          <fieldset className="space-y-2 border-t-2 border-[var(--ink-midnight)] pt-3">
            <legend className="text-sm font-bold text-[var(--ink-midnight)]">
              {copy.framingLabel}
            </legend>
            <div className="grid grid-cols-2 gap-2" role="group" aria-label={copy.framingLabel}>
              {FRAMING_MODES.map((mode) => {
                const active = params.framing === mode;
                return (
                  <button
                    key={mode}
                    type="button"
                    data-testid={`framing-option-${mode}`}
                    aria-pressed={active}
                    onClick={() => onParamsChange({ framing: mode })}
                    className={cn(
                      'min-h-11 border-2 border-[var(--ink-midnight)] px-3 text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                      active
                        ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                        : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
                    )}
                  >
                    {framingLabel(mode, copy)}
                  </button>
                );
              })}
            </div>
            <p className="text-pretty text-xs text-[var(--ink-muted)]">
              {params.framing === 'contain' ? copy.framingFitNote : copy.framingFillNote}
            </p>
          </fieldset>
        )}

        {showSwitches && (
          <div className="space-y-2 border-t-2 border-[var(--ink-midnight)] pt-3">
            {spec.allowFaceCrop && (
              <SwitchRow
                id="face-crop-switch"
                label={copy.faceCropLabel}
                hint={faceCropHint}
                checked={params.face_crop}
                onCheckedChange={(checked) => onParamsChange({ face_crop: checked })}
              />
            )}
            {spec.allowRemoveBg && (
              <SwitchRow
                id="remove-bg-switch"
                label={copy.removeBgLabel}
                hint={removeBgHint}
                checked={params.remove_bg}
                onCheckedChange={(checked) => onParamsChange({ remove_bg: checked })}
              />
            )}
            {showOutlineToggle && (
              <SwitchRow
                id="sel-out-switch"
                label={copy.selOutLabel}
                checked={params.outline_mode === 'sel-out'}
                onCheckedChange={(checked) =>
                  onParamsChange({ outline_mode: checked ? 'sel-out' : 'none' })
                }
              />
            )}
          </div>
        )}

        {showDither && (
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
              value={Math.max(0, spec.ditherSteps.indexOf(params.dither_strength))}
              onChange={(e) => {
                const idx = Number(e.target.value);
                onParamsChange({ dither_strength: spec.ditherSteps[idx] ?? 0 });
              }}
              className="min-h-11 w-full cursor-pointer accent-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
            />
          </div>
        )}

        <fieldset className="space-y-2">
          <legend className="text-sm font-bold text-[var(--ink-midnight)]">
            {copy.scaleLabel}
          </legend>
          <div className="grid grid-cols-4 gap-2">
            {SCALE_FACTORS.map((scale) => {
              const active = params.scale_factor === scale;
              return (
                <button
                  key={scale}
                  type="button"
                  data-testid={`scale-option-${scale}`}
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
            disabled={convertDisabled}
            aria-describedby={disabledHint ? 'convert-disabled-reason' : undefined}
            className={cn(
              'pixel-press pixel-shadow-sm flex min-h-12 w-full items-center justify-center border-2 border-[var(--ink-midnight)] bg-[var(--accent-gold)] px-4 text-sm font-bold text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
              'disabled:cursor-not-allowed disabled:bg-[var(--surface-linen)] disabled:text-[var(--ink-muted)] disabled:shadow-none',
            )}
          >
            <span>{isConverting ? copy.converting : copy.convertButton}</span>
          </button>
          {disabledHint && (
            <p id="convert-disabled-reason" className="text-xs text-[var(--ink-muted)]">
              {disabledHint}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

interface SwitchRowProps {
  id: string;
  label: string;
  hint?: string;
  checked: boolean;
  onCheckedChange: (checked: boolean) => void;
}

function SwitchRow({ id, label, hint, checked, onCheckedChange }: SwitchRowProps) {
  const hintId = hint ? `${id}-hint` : undefined;
  return (
    <div className="flex items-start justify-between gap-3 py-1">
      <div className="min-w-0">
        <label
          htmlFor={id}
          className="block cursor-pointer text-sm font-semibold text-[var(--ink-midnight)]"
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
        aria-describedby={hintId}
        onCheckedChange={onCheckedChange}
        className={cn(
          'relative inline-flex h-11 w-16 shrink-0 items-center border-2 border-[var(--ink-midnight)] p-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
          checked ? 'bg-[var(--ink-midnight)]' : 'bg-[var(--surface-linen)]',
        )}
      >
        <Switch.Thumb
          className={cn(
            'block size-7 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] pixel-surface-transition',
            checked && 'translate-x-5',
          )}
        />
      </Switch.Root>
    </div>
  );
}
