import { cn } from '../lib/cn';
import type { CopyBundle } from '../lib/i18n';
import type { GridSize, PresetId } from '../lib/types';

interface GridTilePickerProps {
  copy: CopyBundle;
  preset: PresetId;
  grids: readonly GridSize[];
  value: GridSize;
  onChange: (grid: GridSize) => void;
}

const ASPECT_BOX: Record<GridSize, { width: number; height: number }> = {
  '16x16': { width: 12, height: 12 },
  '24x24': { width: 18, height: 18 },
  '32x32': { width: 10, height: 10 },
  '48x48': { width: 14, height: 14 },
  '64x64': { width: 18, height: 18 },
  '160x90': { width: 18, height: 10 },
  '256x144': { width: 24, height: 14 },
  '320x180': { width: 30, height: 17 },
};

const AVATAR_SUBTITLE: Partial<Record<GridSize, string>> = {
  '32x32': 'Mini',
  '48x48': 'Standard',
  '64x64': 'Detailed',
};

export function GridTilePicker({ copy, preset, grids, value, onChange }: GridTilePickerProps) {
  return (
    <fieldset className="space-y-2">
      <legend className="text-sm font-bold text-[var(--ink-midnight)]">
        {copy.gridLabel}
      </legend>
      <div
        className={cn('grid gap-2', grids.length === 2 ? 'grid-cols-2' : 'grid-cols-3')}
      >
        {grids.map((grid) => {
          const active = value === grid;
          const box = ASPECT_BOX[grid];
          const subtitle = preset === 'avatar' ? AVATAR_SUBTITLE[grid] : undefined;
          const label = grid.replace('x', '×');
          return (
            <button
              key={grid}
              type="button"
              aria-pressed={active}
              onClick={() => onChange(grid)}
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
    </fieldset>
  );
}
