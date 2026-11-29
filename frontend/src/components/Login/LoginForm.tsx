"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { Alert } from "@/components/ReusableUi/Alert";
import { Button } from "@/components/ReusableUi/Button";
import { FormField } from "@/components/ReusableUi/FormField";
import { useAuth } from "@/context/AuthContext";
import { getErrorMessage } from "@/services/api";

export function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      router.replace("/social");
    } catch (err) {
      setError(getErrorMessage(err, "Unable to log in."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="panel mx-auto flex w-full max-w-md flex-col gap-5 p-6">
      <div>
        <h1 className="section-title">Log in</h1>
        <p className="section-copy">Access your Social Media integrations.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      <FormField
        label="Email"
        name="email"
        type="email"
        autoComplete="email"
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        required
      />
      <FormField
        label="Password"
        name="password"
        type="password"
        autoComplete="current-password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        required
      />
      <Button type="submit" disabled={submitting}>
        {submitting ? "Signing in..." : "Log in"}
      </Button>
      <p className="muted text-sm">
        Need an account?{" "}
        <Link href="/signup" className="text-accent cursor-pointer">
          Sign up
        </Link>
      </p>
    </form>
  );
}
