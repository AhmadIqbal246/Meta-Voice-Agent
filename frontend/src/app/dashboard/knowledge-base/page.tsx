import { DashboardShell } from "@/components/Layout/DashboardShell";
import { KnowledgeBaseWorkspace } from "@/components/KnowledgeBase/KnowledgeBaseWorkspace";
import { AuthGuard } from "@/components/ReusableUi/AuthGuard";

export default function KnowledgeBasePage() {
  return (
    <AuthGuard>
      <DashboardShell>
        <KnowledgeBaseWorkspace />
      </DashboardShell>
    </AuthGuard>
  );
}
