"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { Alert } from "@/components/ReusableUi/Alert";
import { Button } from "@/components/ReusableUi/Button";
import { FormField } from "@/components/ReusableUi/FormField";
import { useAuth } from "@/context/AuthContext";
import { getErrorMessage } from "@/services/api";

export function SignupForm() {
  const { signup } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await signup(name, email, password);
      router.replace("/social");
    } catch (err) {
      setError(getErrorMessage(err, "Unable to create account."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="panel mx-auto flex w-full max-w-md flex-col gap-5 p-6">
      <div>
        <h1 className="section-title">Create account</h1>
        <p className="section-copy">Start with local auth, then connect Facebook.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      <FormField
        label="Name"
        name="name"
        autoComplete="name"
        value={name}
        onChange={(event) => setName(event.target.value)}
        required
      />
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
        autoComplete="new-password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        required
      />
      <Button type="submit" disabled={submitting}>
        {submitting ? "Creating..." : "Sign up"}
      </Button>
      <p className="muted text-sm">
        Already registered?{" "}
        <Link href="/login" className="text-accent cursor-pointer">
          Log in
        </Link>
      </p>
    </form>
  );
}
