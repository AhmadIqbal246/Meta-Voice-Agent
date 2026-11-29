import type { DocumentStatus } from "@/services/knowledge";

const STYLES: Record<DocumentStatus, { className: string; label: string }> = {
  processing: { className: "badge-warning", label: "Processing" },
  ready: { className: "badge-success", label: "Ready" },
  failed: { className: "badge-danger", label: "Failed" },
};

export function StatusBadge({ status }: { status: DocumentStatus }) {
  const style = STYLES[status] ?? STYLES.failed;
  return (
    <span className={`badge ${style.className} gap-1.5`}>
      {status === "processing" ? <span className="spinner" aria-hidden="true" /> : null}
      {style.label}
    </span>
  );
}
