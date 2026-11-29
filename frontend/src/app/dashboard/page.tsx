import { DashboardHome } from "@/components/Dashboard/DashboardHome";
import { DashboardShell } from "@/components/Layout/DashboardShell";
import { AuthGuard } from "@/components/ReusableUi/AuthGuard";

export default function DashboardPage() {
  return (
    <AuthGuard>
      <DashboardShell>
        <DashboardHome />
      </DashboardShell>
    </AuthGuard>
  );
}
