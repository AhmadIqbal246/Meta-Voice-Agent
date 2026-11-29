"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { LandingHero } from "@/components/HomePage/LandingHero";
import { useAuth } from "@/context/AuthContext";

export default function LoginPage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) {
      router.replace("/dashboard");
    }
  }, [loading, user, router]);

  if (loading) {
    return <p className="muted">Loading...</p>;
  }

  if (user) {
    return <p className="muted">Redirecting...</p>;
  }

  return <LandingHero />;
}
