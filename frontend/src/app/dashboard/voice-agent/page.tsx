import { DashboardShell } from "@/components/Layout/DashboardShell";
import { VoiceAgentWorkspace } from "@/components/VoiceAgent/VoiceAgentWorkspace";
import { AuthGuard } from "@/components/ReusableUi/AuthGuard";

export default function VoiceAgentPage() {
  return (
    <AuthGuard>
      <DashboardShell>
        <VoiceAgentWorkspace />
      </DashboardShell>
    </AuthGuard>
  );
}
