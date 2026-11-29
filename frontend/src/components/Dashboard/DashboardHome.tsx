"use client";

import Link from "next/link";

import { useAuth } from "@/context/AuthContext";

export function DashboardHome() {
  const { user } = useAuth();

  return (
    <section className="panel p-6">
      <h1 className="section-title">Welcome, {user?.name}</h1>
      <p className="section-copy">
        You are signed in with Facebook Login. Use Connect Facebook in the sidebar to link Pages and
        WhatsApp Business assets.
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <Link href="/dashboard/connect-facebook" className="btn btn-primary cursor-pointer">
          Connect Facebook
        </Link>
        <span className={`badge ${user?.facebook_connected ? "badge-success" : "badge-warning"}`}>
          Integration: {user?.facebook_connected ? "Connected" : "Not connected"}
        </span>
      </div>
    </section>
  );
}
