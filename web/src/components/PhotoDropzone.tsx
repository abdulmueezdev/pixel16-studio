import { useState, type DragEvent } from 'react';
import { cn } from '../lib/cn';
import type { CopyBundle } from '../lib/i18n';

interface PhotoDropzoneProps {
  copy: CopyBundle;
  file: File | null;
  fileDimensions: { width: number; height: number } | null;
  fileError: string | null;
  onSelectFile: (file: File) => void;
  onClearFile: () => void;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KiB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

export function PhotoDropzone({
  copy,
  file,
  fileDimensions,
  fileError,
  onSelectFile,
  onClearFile,
}: PhotoDropzoneProps) {
  const [dragging, setDragging] = useState(false);

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    const dropped = event.dataTransfer.files?.[0];
    if (dropped) {
      onSelectFile(dropped);
    }
  };

  const errorId = fileError ? 'photo-upload-error' : undefined;

  return (
    <div className="space-y-2">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={cn(
          'flex flex-col gap-2 border-2 border-dashed border-[var(--ink-midnight)] p-3 sm:flex-row sm:items-center sm:justify-between',
          dragging ? 'bg-[var(--accent-gold-soft)]' : 'bg-[var(--surface-linen)]',
        )}
      >
        <div className="flex flex-wrap items-center gap-2">
          <input
            id="photo-upload"
            type="file"
            accept="image/png,image/jpeg"
            aria-describedby={errorId ? `photo-upload-hint ${errorId}` : 'photo-upload-hint'}
            aria-invalid={fileError ? true : undefined}
            onChange={(e) => {
              const chosen = e.target.files?.[0];
              if (chosen) {
                onSelectFile(chosen);
              }
              e.target.value = '';
            }}
            className="peer sr-only"
          />
          <label
            htmlFor="photo-upload"
            className="pixel-press inline-flex min-h-11 cursor-pointer items-center border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] peer-focus-visible:outline-none peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--ink-midnight)] peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-[var(--surface-linen)]"
          >
            {copy.uploadButton}
          </label>

          {file && (
            <button
              type="button"
              onClick={onClearFile}
              className="min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--status-error)] hover:bg-[var(--surface-linen)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-linen)]"
            >
              {copy.clearPhoto}
            </button>
          )}
        </div>

        <div className="min-w-0 flex-1 sm:text-end">
          {file ? (
            <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-[var(--ink-midnight)] sm:justify-end">
              <span className="max-w-full truncate font-semibold">{file.name}</span>
              <span className="tabular-nums text-[var(--ink-muted)]">
                {formatBytes(file.size)}
              </span>
              {fileDimensions && (
                <span className="tabular-nums text-[var(--ink-muted)]">
                  {fileDimensions.width}×{fileDimensions.height} px
                </span>
              )}
            </div>
          ) : (
            <p id="photo-upload-hint" className="text-pretty text-xs text-[var(--ink-muted)]">
              {dragging ? copy.uploadDropActive : copy.uploadHint}
            </p>
          )}
          {file && (
            <p id="photo-upload-hint" className="sr-only">
              {copy.uploadHint}
            </p>
          )}
        </div>
      </div>

      {fileError && (
        <p
          id="photo-upload-error"
          role="alert"
          className="text-sm font-semibold text-[var(--status-error)]"
        >
          {fileError}
        </p>
      )}
    </div>
  );
}
