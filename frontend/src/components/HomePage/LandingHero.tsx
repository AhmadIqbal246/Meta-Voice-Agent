"use client";

import { useState } from "react";

import { Alert } from "@/components/ReusableUi/Alert";
import { Button } from "@/components/ReusableUi/Button";
import { useAuth } from "@/context/AuthContext";
import { getErrorMessage } from "@/services/api";

export function LandingHero() {
  const { loginWithFacebook } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function onLogin() {
    setError("");
    setLoading(true);
    try {
      await loginWithFacebook();
    } catch (err) {
      setError(getErrorMessage(err, "Unable to start Facebook login."));
      setLoading(false);
    }
  }

  return (
    <section className="panel p-8 sm:p-12">
      <div className="mx-auto flex max-w-2xl flex-col gap-5">
        <p className="text-sm font-semibold uppercase tracking-[0.18em] text-accent">Signal Desk</p>
        <h1 className="font-display text-4xl font-bold leading-tight sm:text-5xl">
          Login with Facebook
        </h1>
        <p className="muted max-w-xl text-base leading-7">
          Sign in with Facebook Login, then open the dashboard to connect Pages and WhatsApp Business
          assets.
        </p>
        {error ? <Alert>{error}</Alert> : null}
        <div>
          <Button onClick={onLogin} disabled={loading}>
            {loading ? "Redirecting..." : "Login with Facebook"}
          </Button>
        </div>
      </div>
    </section>
  );
}
