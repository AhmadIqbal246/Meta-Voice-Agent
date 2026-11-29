"use client";

import { DocumentTable } from "@/components/KnowledgeBase/DocumentTable";
import { DocumentUpload } from "@/components/KnowledgeBase/DocumentUpload";
import { Alert } from "@/components/ReusableUi/Alert";
import { Button } from "@/components/ReusableUi/Button";
import { useKnowledgeBase } from "@/hooks/useKnowledgeBase";

export function KnowledgeBaseWorkspace() {
  const { documents, loading, uploading, uploadProgress, deletingId, error, notice, refresh, upload, remove } =
    useKnowledgeBase();
  const readyCount = documents.filter((document) => document.status === "ready").length;

  return (
    <div className="flex flex-col gap-5">
      <section className="panel p-5">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="font-display text-2xl font-bold">Knowledge Base</h1>
            <p className="muted mt-1 max-w-2xl text-sm">
              Upload business documents. They are split into sections, embedded and stored in your
              private search index. Messenger, WhatsApp, Test Chat and the Voice Agent all answer from
              this knowledge.
            </p>
          </div>
          <span className="badge badge-muted">{readyCount} ready</span>
        </div>
        <div className="mt-5">
          <DocumentUpload uploading={uploading} progress={uploadProgress} onUpload={upload} />
        </div>
        <div className="mt-4 flex flex-col gap-2" aria-live="polite">
          {error ? <Alert tone="danger">{error}</Alert> : null}
          {notice && !error ? <Alert tone="success">{notice}</Alert> : null}
        </div>
      </section>

      <section className="panel overflow-hidden">
        <div className="flex items-center justify-between gap-3 border-b border-border p-5">
          <h2 className="font-display text-lg font-bold">Documents</h2>
          <Button variant="secondary" onClick={() => void refresh()} disabled={loading}>
            {loading ? "Refreshing..." : "Refresh"}
          </Button>
        </div>
        <DocumentTable documents={documents} loading={loading} deletingId={deletingId} onDelete={remove} />
      </section>
    </div>
  );
}
