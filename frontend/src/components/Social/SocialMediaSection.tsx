"use client";

import { useEffect } from "react";
import { useSearchParams } from "next/navigation";

import { Alert } from "@/components/ReusableUi/Alert";
import { FacebookConnectCard } from "@/components/Social/FacebookConnectCard";
import { PagesPanel } from "@/components/Social/PagesPanel";
import { WhatsAppPanel } from "@/components/Social/WhatsAppPanel";
import { useAuth } from "@/context/AuthContext";
import { useSocialData } from "@/hooks/useSocialData";

export function SocialMediaSection() {
  const searchParams = useSearchParams();
  const { refreshUser } = useAuth();
  const {
    account,
    pages,
    businesses,
    phones,
    loading,
    connecting,
    disconnecting,
    syncingPages,
    syncingWhatsApp,
    message,
    error,
    setMessage,
    setError,
    load,
    connectFacebook,
    disconnectFacebook,
    refreshPages,
    refreshWhatsApp,
  } = useSocialData();

  useEffect(() => {
    const connected = searchParams.get("connected");
    const oauthError = searchParams.get("error");
    if (connected === "1") {
      setMessage("Facebook integration connected.");
      void refreshUser();
      void load();
    }
    if (oauthError) {
      setError(`Facebook connect failed: ${oauthError}`);
    }
  }, [searchParams, setMessage, setError, refreshUser, load]);

  if (loading) {
    return <p className="muted">Loading Connect Facebook...</p>;
  }

  const connected = Boolean(account?.connected);

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="section-title">Connect Facebook</h1>
        <p className="section-copy">
          Link Facebook for Pages and WhatsApp Business discovery. This is separate from login.
        </p>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      {message ? <Alert tone="success">{message}</Alert> : null}
      <FacebookConnectCard
        account={account}
        connecting={connecting}
        disconnecting={disconnecting}
        onConnect={connectFacebook}
        onDisconnect={async () => {
          await disconnectFacebook();
          await refreshUser();
        }}
      />
      <PagesPanel
        pages={pages}
        disabled={!connected}
        syncing={syncingPages}
        onSync={refreshPages}
      />
      <WhatsAppPanel
        businesses={businesses}
        phones={phones}
        disabled={!connected}
        syncing={syncingWhatsApp}
        onSync={refreshWhatsApp}
      />
    </div>
  );
}
