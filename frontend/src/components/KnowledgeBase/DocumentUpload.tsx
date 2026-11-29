"use client";

import { useRef, useState, type ChangeEvent, type DragEvent, type KeyboardEvent } from "react";

import { ALLOWED_EXTENSIONS, MAX_UPLOAD_MB } from "@/services/knowledge";

type DocumentUploadProps = {
  uploading: boolean;
  progress: number;
  onUpload: (file: File) => Promise<boolean>;
};

export function DocumentUpload({ uploading, progress, onUpload }: DocumentUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  async function handleFiles(files: FileList | null) {
    const file = files?.[0];
    if (!file || uploading) {
      return;
    }
    await onUpload(file);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  function openPicker() {
    if (!uploading) {
      inputRef.current?.click();
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openPicker();
    }
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    void handleFiles(event.dataTransfer.files);
  }

  return (
    <div className="flex flex-col gap-3">
      <div
        role="button"
        tabIndex={uploading ? -1 : 0}
        aria-disabled={uploading}
        className={`dropzone ${dragging ? "dropzone-active" : ""} ${uploading ? "dropzone-disabled" : ""}`}
        onClick={openPicker}
        onKeyDown={handleKeyDown}
        onDragOver={(event) => {
          event.preventDefault();
          if (!uploading) {
            setDragging(true);
          }
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <p className="font-semibold text-fg">
          {uploading ? "Uploading..." : "Drop a document here or click to choose"}
        </p>
        <p className="text-sm">
          {ALLOWED_EXTENSIONS.join(", ").toUpperCase()} · up to {MAX_UPLOAD_MB} MB · text-based PDFs
          only (no scans)
        </p>
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          accept={ALLOWED_EXTENSIONS.join(",")}
          onChange={(event: ChangeEvent<HTMLInputElement>) => void handleFiles(event.target.files)}
          disabled={uploading}
        />
      </div>
      {uploading ? (
        <div className="progress" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
          <div className="progress-bar" style={{ width: `${progress}%` }} />
        </div>
      ) : null}
    </div>
  );
}
