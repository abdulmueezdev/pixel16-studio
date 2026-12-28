import { useEffect, useState } from 'react';
import { cn } from '../lib/cn';
import type { CopyBundle } from '../lib/i18n';
import {
  MAX_GRID_AREA,
  MAX_GRID_AXIS,
  MIN_GRID_AXIS,
  parseGridSize,
  validateGridDimensions,
} from '../lib/presets';
import type { GridSize, PresetId } from '../lib/types';

interface GridTilePickerProps {
  copy: CopyBundle;
  preset: PresetId;
  grids: readonly GridSize[];
  value: GridSize;
  gridError: string | null;
  onChange: (grid: GridSize) => void;
  onGridErrorChange: (error: string | null) => void;
}

const ASPECT_BOX: Record<string, { width: number; height: number }> = {
  '16x16': { width: 12, height: 12 },
  '24x24': { width: 18, height: 18 },
  '32x32': { width: 10, height: 10 },
  '48x48': { width: 14, height: 14 },
  '64x64': { width: 18, height: 18 },
  '160x90': { width: 18, height: 10 },
  '256x144': { width: 24, height: 14 },
  '320x180': { width: 30, height: 17 },
};

const AVATAR_SUBTITLE: Record<string, string> = {
  '32x32': 'Mini',
  '48x48': 'Standard',
  '64x64': 'Detailed',
};

const DIGITS_RE = /^\d+$/;

function parseAxisDraft(raw: string): number {
  const trimmed = raw.trim();
  if (!DIGITS_RE.test(trimmed)) return Number.NaN;
  return Number(trimmed);
}

export function GridTilePicker({
  copy,
  preset,
  grids,
  value,
  gridError,
  onChange,
  onGridErrorChange,
}: GridTilePickerProps) {
  const parsed = parseGridSize(value);
  const [widthDraft, setWidthDraft] = useState(String(parsed.width));
  const [heightDraft, setHeightDraft] = useState(String(parsed.height));

  useEffect(() => {
    const next = parseGridSize(value);
    setWidthDraft(String(next.width));
    setHeightDraft(String(next.height));
  }, [value]);

  const commitDimensions = (nextW: string, nextH: string) => {
    setWidthDraft(nextW);
    setHeightDraft(nextH);
    const w = parseAxisDraft(nextW);
    const h = parseAxisDraft(nextH);
    const check = validateGridDimensions(w, h);
    if (!check.ok) {
      onGridErrorChange(check.message);
      return;
    }
    onGridErrorChange(null);
    onChange(`${w}x${h}`);
  };

  const stepAxis = (axis: 'width' | 'height', delta: number) => {
    const current = parseAxisDraft(axis === 'width' ? widthDraft : heightDraft);
    const base = Number.isInteger(current)
      ? current
      : axis === 'width'
        ? parsed.width
        : parsed.height;
    const clamped = Math.min(MAX_GRID_AXIS, Math.max(MIN_GRID_AXIS, base + delta));
    if (axis === 'width') {
      commitDimensions(String(clamped), heightDraft);
    } else {
      commitDimensions(widthDraft, String(clamped));
    }
  };

  const draftW = parseAxisDraft(widthDraft);
  const draftH = parseAxisDraft(heightDraft);
  const area = Number.isInteger(draftW) && Number.isInteger(draftH) ? draftW * draftH : null;

  return (
    <fieldset className="space-y-2">
      <legend className="text-sm font-bold text-[var(--ink-midnight)]">
        {copy.gridLabel}
      </legend>
      <div
        className={cn('grid gap-2', grids.length === 2 ? 'grid-cols-2' : 'grid-cols-3')}
      >
        {grids.map((grid) => {
          const active = !gridError && value === grid;
          const box = ASPECT_BOX[grid] ?? { width: 16, height: 16 };
          const subtitle = preset === 'avatar' ? AVATAR_SUBTITLE[grid] : undefined;
          const label = grid.replace('x', '×');
          return (
            <button
              key={grid}
              type="button"
              aria-pressed={active}
              onClick={() => {
                onGridErrorChange(null);
                onChange(grid);
              }}
              className={cn(
                'flex min-h-14 flex-col items-center justify-center gap-1 border-2 border-[var(--ink-midnight)] px-1.5 py-2 text-center focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-cream)]',
                active
                  ? 'bg-[var(--ink-midnight)] text-[var(--surface-cream)]'
                  : 'bg-[var(--surface-cream)] text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)]',
              )}
            >
              <span className="flex h-5 items-center justify-center" aria-hidden="true">
                <span
                  style={{ width: `${box.width}px`, height: `${box.height}px` }}
                  className={cn(
                    'block border-2',
                    active
                      ? 'border-[var(--accent-gold)] bg-[var(--accent-gold-soft)]'
                      : 'border-[var(--ink-midnight)] bg-[var(--surface-linen)]',
                  )}
                />
              </span>
              <span className="text-xs font-bold tabular-nums leading-tight">{label}</span>
              {subtitle && (
                <span
                  className={cn(
                    'text-[11px] font-semibold leading-tight',
                    active ? 'text-[var(--surface-cream)]' : 'text-[var(--ink-muted)]',
                  )}
                >
                  {subtitle}
                </span>
              )}
            </button>
          );
        })}
      </div>

      <div className="space-y-2 border-2 border-[var(--ink-midnight)] bg-[var(--surface-linen)] p-2.5">
        <div className="grid grid-cols-1 gap-2">
          <AxisStepper
            id="custom-grid-width"
            testId="custom-grid-width"
            label={copy.customWidthLabel}
            value={widthDraft}
            invalid={Boolean(gridError)}
            errorId={gridError ? 'custom-grid-error' : undefined}
            canDecrease={!Number.isInteger(draftW) || draftW > MIN_GRID_AXIS}
            canIncrease={!Number.isInteger(draftW) || draftW < MAX_GRID_AXIS}
            onChange={(next) => commitDimensions(next, heightDraft)}
            onStep={(delta) => stepAxis('width', delta)}
          />
          <AxisStepper
            id="custom-grid-height"
            testId="custom-grid-height"
            label={copy.customHeightLabel}
            value={heightDraft}
            invalid={Boolean(gridError)}
            errorId={gridError ? 'custom-grid-error' : undefined}
            canDecrease={!Number.isInteger(draftH) || draftH > MIN_GRID_AXIS}
            canIncrease={!Number.isInteger(draftH) || draftH < MAX_GRID_AXIS}
            onChange={(next) => commitDimensions(widthDraft, next)}
            onStep={(delta) => stepAxis('height', delta)}
          />
        </div>

        <p className="font-pixel-badge tabular-nums text-[11px] text-[var(--ink-muted)]">
          {area !== null
            ? `${draftW}×${draftH} = ${area.toLocaleString('en-US')} / ${MAX_GRID_AREA.toLocaleString('en-US')} px`
            : `${MIN_GRID_AXIS}–${MAX_GRID_AXIS} px per side, max ${MAX_GRID_AREA.toLocaleString('en-US')} px`}
        </p>

        {gridError && (
          <p
            id="custom-grid-error"
            data-testid="custom-grid-error"
            role="alert"
            aria-live="polite"
            className="text-xs font-bold text-[var(--status-error)]"
          >
            {gridError}
          </p>
        )}
      </div>
    </fieldset>
  );
}

interface AxisStepperProps {
  id: string;
  testId: string;
  label: string;
  value: string;
  invalid: boolean;
  errorId?: string;
  canDecrease: boolean;
  canIncrease: boolean;
  onChange: (value: string) => void;
  onStep: (delta: number) => void;
}

function AxisStepper({
  id,
  testId,
  label,
  value,
  invalid,
  errorId,
  canDecrease,
  canIncrease,
  onChange,
  onStep,
}: AxisStepperProps) {
  return (
    <div className="min-w-0 space-y-1">
      <label htmlFor={id} className="block text-xs font-bold text-[var(--ink-midnight)]">
        {label}
      </label>
      <div className="flex items-stretch gap-1">
        <button
          type="button"
          aria-label={`Decrease ${label.toLowerCase()}`}
          disabled={!canDecrease}
          onClick={() => onStep(-8)}
          className="min-h-11 min-w-11 shrink-0 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] text-base font-bold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
        >
          −
        </button>
        <input
          id={id}
          data-testid={testId}
          type="text"
          inputMode="numeric"
          value={value}
          aria-invalid={invalid}
          aria-describedby={errorId}
          onChange={(e) => onChange(e.target.value)}
          className={cn(
            'min-h-11 w-full min-w-0 border-2 bg-[var(--surface-cream)] px-1 text-center text-sm font-bold tabular-nums text-[var(--ink-midnight)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]',
            invalid ? 'border-[var(--status-error)]' : 'border-[var(--ink-midnight)]',
          )}
        />
        <button
          type="button"
          aria-label={`Increase ${label.toLowerCase()}`}
          disabled={!canIncrease}
          onClick={() => onStep(8)}
          className="min-h-11 min-w-11 shrink-0 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] text-base font-bold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)]"
        >
          +
        </button>
      </div>
    </div>
  );
}
