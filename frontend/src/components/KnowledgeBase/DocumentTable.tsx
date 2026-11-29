"use client";

import { useState } from "react";

import { StatusBadge } from "@/components/KnowledgeBase/StatusBadge";
import { Button } from "@/components/ReusableUi/Button";
import type { KnowledgeDocument } from "@/services/knowledge";

type DocumentTableProps = {
  documents: KnowledgeDocument[];
  loading: boolean;
  deletingId: number | null;
  onDelete: (documentId: number) => Promise<void>;
};

function formatSize(bytes: number) {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentTable({ documents, loading, deletingId, onDelete }: DocumentTableProps) {
  const [confirmId, setConfirmId] = useState<number | null>(null);

  if (loading && documents.length === 0) {
    return <p className="muted p-5 text-sm">Loading documents...</p>;
  }
  if (documents.length === 0) {
    return (
      <div className="p-5 text-sm">
        <p className="font-medium">No documents yet.</p>
        <p className="muted mt-1">
          Upload your FAQs, price lists, policies or service descriptions. The assistant will answer
          customers only from these documents.
        </p>
      </div>
    );
  }

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>Document</th>
            <th>Status</th>
            <th>Sections</th>
            <th>Uploaded</th>
            <th aria-label="Actions" />
          </tr>
        </thead>
        <tbody>
          {documents.map((document) => {
            const deleting = deletingId === document.id;
            const confirming = confirmId === document.id;
            return (
              <tr key={document.id}>
                <td className="max-w-[22rem]">
                  <div className="break-words font-medium">{document.filename}</div>
                  <div className="muted text-xs">{formatSize(document.size_bytes)}</div>
                  {document.status === "failed" && document.error_message ? (
                    <div className="mt-1 text-xs text-danger">{document.error_message}</div>
                  ) : null}
                </td>
                <td>
                  <StatusBadge status={document.status} />
                </td>
                <td>{document.status === "ready" ? document.chunk_count : "—"}</td>
                <td className="muted whitespace-nowrap text-sm">
                  {new Date(document.created_at).toLocaleString()}
                </td>
                <td className="text-right">
                  {confirming ? (
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="secondary"
                        className="text-danger"
                        disabled={deleting}
                        onClick={async () => {
                          await onDelete(document.id);
                          setConfirmId(null);
                        }}
                      >
                        {deleting ? "Deleting..." : "Confirm"}
                      </Button>
                      <Button variant="ghost" disabled={deleting} onClick={() => setConfirmId(null)}>
                        Cancel
                      </Button>
                    </div>
                  ) : (
                    <Button
                      variant="ghost"
                      disabled={deletingId !== null}
                      onClick={() => setConfirmId(document.id)}
                    >
                      Delete
                    </Button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
