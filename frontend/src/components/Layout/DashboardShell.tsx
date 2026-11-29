"use client";

import { Button } from "@/components/ReusableUi/Button";
import { DashboardSidebar } from "@/components/Layout/DashboardSidebar";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const { logout } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="dashboard-shell">
      <DashboardSidebar />
      <div className="dashboard-main">
        <header className="dashboard-topbar">
          <p className="muted text-sm">Facebook integration workspace</p>
          <div className="flex items-center gap-2">
            <Button variant="ghost" onClick={toggleTheme} aria-label="Toggle theme">
              {theme === "light" ? "Dark" : "Light"}
            </Button>
            <Button variant="secondary" onClick={logout}>
              Log out
            </Button>
          </div>
        </header>
        <div className="dashboard-content">{children}</div>
      </div>
    </div>
  );
}
