"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

export default function SocialRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/dashboard/connect-facebook");
  }, [router]);

  return <p className="muted">Redirecting...</p>;
}
