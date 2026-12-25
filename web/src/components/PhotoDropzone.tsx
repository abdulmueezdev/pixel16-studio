import { useRef, useState, type DragEvent } from 'react';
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
  const inputRef = useRef<HTMLInputElement>(null);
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
      <label
        htmlFor="photo-upload"
        className="block text-sm font-bold text-[var(--ink-midnight)]"
      >
        {copy.uploadLabel}
      </label>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={cn(
          'flex flex-col gap-3 border-2 border-dashed border-[var(--ink-midnight)] p-3',
          dragging ? 'bg-[var(--accent-gold-soft)]' : 'bg-[var(--surface-linen)]',
        )}
      >
        <input
          ref={inputRef}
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
          className="sr-only"
        />

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="pixel-press min-h-11 border-2 border-[var(--ink-midnight)] bg-[var(--surface-cream)] px-3 text-sm font-semibold text-[var(--ink-midnight)] hover:bg-[var(--accent-gold-soft)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ink-midnight)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--surface-linen)]"
          >
            {copy.uploadButton}
          </button>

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

        <p id="photo-upload-hint" className="text-pretty text-xs text-[var(--ink-muted)]">
          {dragging ? copy.uploadDropActive : copy.uploadHint}
        </p>

        {file && (
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t-2 border-[var(--ink-midnight)] pt-2 text-xs text-[var(--ink-midnight)]">
            <span className="max-w-full truncate font-semibold" title={file.name}>
              {file.name}
            </span>
            <span className="tabular-nums text-[var(--ink-muted)]">
              {formatBytes(file.size)}
            </span>
            {fileDimensions && (
              <span className="tabular-nums text-[var(--ink-muted)]">
                {fileDimensions.width}x{fileDimensions.height} px
              </span>
            )}
          </div>
        )}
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
