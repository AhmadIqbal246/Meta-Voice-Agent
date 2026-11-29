import { DashboardShell } from "@/components/Layout/DashboardShell";
import { AuthGuard } from "@/components/ReusableUi/AuthGuard";
import { MessengerWorkspace } from "@/components/Messenger/MessengerWorkspace";

export default function MessengerPage() {
  return (
    <AuthGuard>
      <DashboardShell>
        <MessengerWorkspace />
      </DashboardShell>
    </AuthGuard>
  );
}
