"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { useAuth } from "@/context/AuthContext";

const links = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/dashboard/connect-facebook", label: "Connect Facebook" },
  { href: "/dashboard/messenger", label: "Messenger" },
  { href: "/dashboard/knowledge-base", label: "Knowledge Base" },
  { href: "/dashboard/test-chat", label: "Test Chat" },
  { href: "/dashboard/voice-agent", label: "Voice Agent" },
  { href: "/dashboard/webhooks", label: "Webhook Events" },
];

export function DashboardSidebar() {
  const pathname = usePathname();
  const { user } = useAuth();

  return (
    <aside className="dashboard-sidebar">
      <div className="dashboard-sidebar-brand">
        <p className="font-display text-lg font-bold">Signal Desk</p>
        <p className="muted text-sm">{user?.name || "Account"}</p>
      </div>
      <nav className="dashboard-sidebar-nav">
        {links.map((link) => {
          const active = pathname === link.href;
          return (
            <Link
              key={link.href}
              href={link.href}
              className={`dashboard-nav-link cursor-pointer ${active ? "dashboard-nav-link-active" : ""}`}
            >
              {link.label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
