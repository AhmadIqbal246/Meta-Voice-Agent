import { DashboardShell } from "@/components/Layout/DashboardShell";
import { AuthGuard } from "@/components/ReusableUi/AuthGuard";
import { WebhookEventsPanel } from "@/components/Webhooks/WebhookEventsPanel";

export default function WebhooksPage() {
  return (
    <AuthGuard>
      <DashboardShell>
        <WebhookEventsPanel />
      </DashboardShell>
    </AuthGuard>
  );
}
