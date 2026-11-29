import { Button } from "@/components/ReusableUi/Button";
import type { FacebookPage } from "@/services/social";

type PagesPanelProps = {
  pages: FacebookPage[];
  disabled: boolean;
  syncing: boolean;
  onSync: () => void;
};

export function PagesPanel({ pages, disabled, syncing, onSync }: PagesPanelProps) {
  return (
    <section className="panel p-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="font-display text-xl font-bold">Facebook Pages</h2>
          <p className="muted mt-1 max-w-xl text-sm">
            Fetch and store page IDs, names, categories, and page access tokens for later integrations.
          </p>
        </div>
        <Button variant="secondary" onClick={onSync} disabled={disabled || syncing}>
          {syncing ? "Syncing..." : "Sync Pages"}
        </Button>
      </div>
      {pages.length === 0 ? (
        <div className="mt-5 rounded-[var(--radius-sm)] border border-border bg-bg-muted p-4 text-sm">
          <p className="font-medium">No pages stored yet.</p>
          <p className="muted mt-1">
            If your Facebook user has no Pages, create one at facebook.com/pages/create and make that
            user an admin, then sync again.
          </p>
        </div>
      ) : (
        <div className="table-wrap mt-5">
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Page ID</th>
                <th>Category</th>
                <th>Tasks</th>
              </tr>
            </thead>
            <tbody>
              {pages.map((page) => (
                <tr key={page.id}>
                  <td>{page.name || "—"}</td>
                  <td>{page.page_id}</td>
                  <td>{page.category || "—"}</td>
                  <td>{page.tasks?.length ? page.tasks.join(", ") : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
