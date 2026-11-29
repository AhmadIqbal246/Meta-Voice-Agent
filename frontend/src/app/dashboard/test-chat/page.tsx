import { DashboardShell } from "@/components/Layout/DashboardShell";
import { TestChatWorkspace } from "@/components/TestChat/TestChatWorkspace";
import { AuthGuard } from "@/components/ReusableUi/AuthGuard";

export default function TestChatPage() {
  return (
    <AuthGuard>
      <DashboardShell>
        <TestChatWorkspace />
      </DashboardShell>
    </AuthGuard>
  );
}
