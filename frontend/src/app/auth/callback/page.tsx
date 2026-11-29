"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { Alert } from "@/components/ReusableUi/Alert";
import { useAuth } from "@/context/AuthContext";

function AuthCallbackContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const { acceptToken } = useAuth();
  const [error, setError] = useState("");

  useEffect(() => {
    const token = searchParams.get("token");
    const oauthError = searchParams.get("error");
    if (oauthError) {
      setError(`Facebook login failed: ${oauthError}`);
      return;
    }
    if (!token) {
      setError("Missing login token.");
      return;
    }
    acceptToken(token)
      .then(() => router.replace("/dashboard"))
      .catch(() => setError("Unable to complete Facebook login."));
  }, [searchParams, acceptToken, router]);

  if (error) {
    return (
      <div className="mx-auto max-w-lg">
        <Alert>{error}</Alert>
      </div>
    );
  }

  return <p className="muted">Completing Facebook login...</p>;
}

export default function AuthCallbackPage() {
  return (
    <Suspense fallback={<p className="muted">Completing Facebook login...</p>}>
      <AuthCallbackContent />
    </Suspense>
  );
}
