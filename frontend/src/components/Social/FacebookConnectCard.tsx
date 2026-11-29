import { Button } from "@/components/ReusableUi/Button";
import type { FacebookAccount } from "@/services/social";

type FacebookConnectCardProps = {
  account: FacebookAccount | null;
  connecting: boolean;
  disconnecting: boolean;
  onConnect: () => void;
  onDisconnect: () => void;
};

export function FacebookConnectCard({
  account,
  connecting,
  disconnecting,
  onConnect,
  onDisconnect,
}: FacebookConnectCardProps) {
  const connected = Boolean(account?.connected);

  return (
    <section className="panel p-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="font-display text-xl font-bold">Connect Facebook</h2>
          <p className="muted mt-1 max-w-xl text-sm">
            Connect the Facebook integration app to fetch Pages and WhatsApp Business assets.
          </p>
        </div>
        {connected ? (
          <div className="flex flex-wrap items-center gap-2">
            <span className="badge badge-success">Connected</span>
            <Button variant="secondary" onClick={onDisconnect} disabled={disconnecting || connecting}>
              {disconnecting ? "Disconnecting..." : "Disconnect"}
            </Button>
            <Button onClick={onConnect} disabled={connecting || disconnecting}>
              {connecting ? "Redirecting..." : "Reconnect"}
            </Button>
          </div>
        ) : (
          <Button onClick={onConnect} disabled={connecting}>
            {connecting ? "Redirecting..." : "Connect Facebook"}
          </Button>
        )}
      </div>
      {connected ? (
        <dl className="mt-5 grid gap-3 sm:grid-cols-2">
          <div>
            <dt className="muted text-xs uppercase tracking-wide">Name</dt>
            <dd>{account?.name || "—"}</dd>
          </div>
          <div>
            <dt className="muted text-xs uppercase tracking-wide">Facebook ID</dt>
            <dd>{account?.facebook_user_id || "—"}</dd>
          </div>
          <div>
            <dt className="muted text-xs uppercase tracking-wide">Email</dt>
            <dd>{account?.email || "—"}</dd>
          </div>
          <div>
            <dt className="muted text-xs uppercase tracking-wide">Connected at</dt>
            <dd>{account?.connected_at ? new Date(account.connected_at).toLocaleString() : "—"}</dd>
          </div>
        </dl>
      ) : null}
    </section>
  );
}
