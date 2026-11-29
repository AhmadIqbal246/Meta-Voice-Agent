import { Suspense } from "react";

import { DashboardShell } from "@/components/Layout/DashboardShell";
import { AuthGuard } from "@/components/ReusableUi/AuthGuard";
import { SocialMediaSection } from "@/components/Social/SocialMediaSection";

export default function ConnectFacebookPage() {
  return (
    <AuthGuard>
      <DashboardShell>
        <Suspense fallback={<p className="muted">Loading Connect Facebook...</p>}>
          <SocialMediaSection />
        </Suspense>
      </DashboardShell>
    </AuthGuard>
  );
}
