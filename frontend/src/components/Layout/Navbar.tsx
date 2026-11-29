"use client";

import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ReusableUi/Button";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { getErrorMessage } from "@/services/api";

export function Navbar() {
  const { user, logout, loginWithFacebook } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [loading, setLoading] = useState(false);

  async function onLogin() {
    setLoading(true);
    try {
      await loginWithFacebook();
    } catch (err) {
      window.alert(getErrorMessage(err, "Unable to start Facebook login."));
      setLoading(false);
    }
  }

  return (
    <header className="border-b border-border bg-bg-elevated">
      <div className="mx-auto flex h-[var(--nav-height)] max-w-[var(--container)] items-center justify-between gap-4 px-4">
        <Link href={user ? "/dashboard" : "/"} className="font-display text-lg font-bold">
          Signal Desk
        </Link>
        <div className="flex items-center gap-2">
          <Button variant="ghost" onClick={toggleTheme} aria-label="Toggle theme">
            {theme === "light" ? "Dark" : "Light"}
          </Button>
          {user ? (
            <>
              <Link href="/dashboard" className="btn btn-secondary cursor-pointer">
                Dashboard
              </Link>
              <Button variant="secondary" onClick={logout}>
                Log out
              </Button>
            </>
          ) : (
            <Button onClick={onLogin} disabled={loading}>
              {loading ? "Redirecting..." : "Login with Facebook"}
            </Button>
          )}
        </div>
      </div>
    </header>
  );
}
