"use client";

import { usePathname } from "next/navigation";

import { Navbar } from "@/components/Layout/Navbar";

export function AppLayoutShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isDashboard = pathname.startsWith("/dashboard");

  if (isDashboard) {
    return <>{children}</>;
  }

  return (
    <div className="app-shell">
      <Navbar />
      <main className="mx-auto w-full max-w-[var(--container)] px-4 py-8">{children}</main>
    </div>
  );
}
