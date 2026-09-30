import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { claimPendingInvite } from "@/lib/invite";
import { api } from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const { data } = await api.get("/auth/me");
      setSession(data);
      return data;
    } catch (error) {
      if (error?.response?.status === 401) {
        try {
          await api.post("/auth/refresh");
          const { data } = await api.get("/auth/me");
          setSession(data);
          return data;
        } catch {
          setSession(false);
          return false;
        }
      }
      setSession(false);
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Returning from Google OAuth: AuthCallback exchanges the session first.
    if (window.location.hash?.includes("session_id=")) {
      setLoading(false);
      return;
    }
    refresh();
  }, [refresh]);

  const login = useCallback(async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    setSession(data);
    setLoading(false);
    return data;
  }, []);

  const register = useCallback(async (email, password) => {
    const { data } = await api.post("/auth/register", { email, password });
    await claimPendingInvite();
    setSession(data);
    setLoading(false);
    return data;
  }, []);

  const exchangeGoogleSession = useCallback(async (sessionId) => {
    const { data } = await api.post("/auth/google/session", { session_id: sessionId });
    await claimPendingInvite();
    setSession(data);
    setLoading(false);
    return data;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("/auth/logout");
    } finally {
      setSession(false);
    }
  }, []);

  const value = useMemo(
    () => ({ session, loading, refresh, login, register, logout, exchangeGoogleSession, setSession }),
    [session, loading, refresh, login, register, logout, exchangeGoogleSession]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
