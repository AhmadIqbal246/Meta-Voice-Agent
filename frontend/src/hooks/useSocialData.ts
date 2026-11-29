"use client";

import { useCallback, useEffect, useState } from "react";

import { getErrorMessage } from "@/services/api";
import {
  BusinessPortfolio,
  FacebookAccount,
  FacebookPage,
  WhatsAppPhoneNumber,
  disconnectFacebookAccount,
  getBusinesses,
  getFacebookAccount,
  getFacebookConnectUrl,
  getFacebookPages,
  getWhatsAppNumbers,
  syncFacebookPages,
  syncWhatsApp,
} from "@/services/social";

export function useSocialData() {
  const [account, setAccount] = useState<FacebookAccount | null>(null);
  const [pages, setPages] = useState<FacebookPage[]>([]);
  const [businesses, setBusinesses] = useState<BusinessPortfolio[]>([]);
  const [phones, setPhones] = useState<WhatsAppPhoneNumber[]>([]);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);
  const [syncingPages, setSyncingPages] = useState(false);
  const [syncingWhatsApp, setSyncingWhatsApp] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [nextAccount, nextPages, nextBusinesses, nextPhones] = await Promise.all([
        getFacebookAccount(),
        getFacebookPages(),
        getBusinesses(),
        getWhatsAppNumbers(),
      ]);
      setAccount(nextAccount);
      setPages(nextPages);
      setBusinesses(nextBusinesses);
      setPhones(nextPhones);
    } catch (err) {
      setError(getErrorMessage(err, "Unable to load social data."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const connectFacebook = useCallback(async () => {
    setConnecting(true);
    setError("");
    try {
      const url = await getFacebookConnectUrl();
      window.location.href = url;
    } catch (err) {
      setError(getErrorMessage(err, "Unable to start Facebook connect."));
      setConnecting(false);
    }
  }, []);

  const disconnectFacebook = useCallback(async () => {
    setDisconnecting(true);
    setError("");
    setMessage("");
    try {
      await disconnectFacebookAccount();
      setAccount({ connected: false });
      setPages([]);
      setBusinesses([]);
      setPhones([]);
      setMessage("Facebook integration disconnected.");
    } catch (err) {
      setError(getErrorMessage(err, "Unable to disconnect Facebook."));
    } finally {
      setDisconnecting(false);
    }
  }, []);

  const refreshPages = useCallback(async () => {
    setSyncingPages(true);
    setError("");
    setMessage("");
    try {
      const nextPages = await syncFacebookPages();
      setPages(nextPages);
      setMessage(
        nextPages.length
          ? `Synced ${nextPages.length} Facebook page(s).`
          : "No Facebook Pages found on this account.",
      );
    } catch (err) {
      setError(getErrorMessage(err, "Unable to sync pages."));
    } finally {
      setSyncingPages(false);
    }
  }, []);

  const refreshWhatsApp = useCallback(async () => {
    setSyncingWhatsApp(true);
    setError("");
    setMessage("");
    try {
      const result = await syncWhatsApp();
      setBusinesses(result.businesses);
      setPhones(result.phone_numbers);
      setMessage(
        `Synced ${result.businesses.length} business portfolio(s) and ${result.phone_numbers.length} WhatsApp number(s).`,
      );
    } catch (err) {
      setError(getErrorMessage(err, "Unable to sync WhatsApp data."));
    } finally {
      setSyncingWhatsApp(false);
    }
  }, []);

  return {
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
  };
}
