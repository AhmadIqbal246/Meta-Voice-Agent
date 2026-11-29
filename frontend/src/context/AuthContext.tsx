"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { setAuthToken } from "@/services/api";
import { AuthUser, fetchMe } from "@/services/auth";
import { getFacebookLoginUrl } from "@/services/social";

type AuthContextValue = {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  loginWithFacebook: () => Promise<void>;
  acceptToken: (token: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);
const TOKEN_KEY = "fb_assignment_token";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const applySession = useCallback(async (nextToken: string | null) => {
    setAuthToken(nextToken);
    setToken(nextToken);
    if (!nextToken) {
      setUser(null);
      return;
    }
    const me = await fetchMe();
    setUser(me);
  }, []);

  useEffect(() => {
    const saved = window.localStorage.getItem(TOKEN_KEY);
    applySession(saved)
      .catch(() => {
        window.localStorage.removeItem(TOKEN_KEY);
        setAuthToken(null);
        setToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, [applySession]);

  const acceptToken = useCallback(async (nextToken: string) => {
    window.localStorage.setItem(TOKEN_KEY, nextToken);
    await applySession(nextToken);
  }, [applySession]);

  const loginWithFacebook = useCallback(async () => {
    const url = await getFacebookLoginUrl();
    window.location.href = url;
  }, []);

  const logout = useCallback(() => {
    window.localStorage.removeItem(TOKEN_KEY);
    setAuthToken(null);
    setToken(null);
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    if (!token) {
      return;
    }
    const me = await fetchMe();
    setUser(me);
  }, [token]);

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      loginWithFacebook,
      acceptToken,
      logout,
      refreshUser,
    }),
    [user, token, loading, loginWithFacebook, acceptToken, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("AuthProvider is missing.");
  }
  return context;
}
