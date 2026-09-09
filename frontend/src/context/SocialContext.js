import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

const SocialContext = createContext(null);

const EMPTY = {
  unread_notifications: 0,
  unread_messages: 0,
  pending_connection_requests: 0,
  counts: { followers: 0, following: 0, connections: 0 },
  feature_flags: {},
};

const POLL_MS = 60000;

/** Small, polled overview payload that drives the shell badges. */
export function SocialProvider({ children }) {
  const { session } = useAuth();
  const [overview, setOverview] = useState(EMPTY);
  const timer = useRef(null);
  const onboarded = session?.account?.onboarding_status === "COMPLETED";

  const refreshOverview = useCallback(async () => {
    if (!onboarded) return EMPTY;
    try {
      const { data } = await api.get("/social/overview");
      setOverview({ ...EMPTY, ...data });
      return data;
    } catch {
      return null;
    }
  }, [onboarded]);

  useEffect(() => {
    if (!onboarded) {
      setOverview(EMPTY);
      return undefined;
    }
    refreshOverview();
    timer.current = setInterval(refreshOverview, POLL_MS);
    return () => clearInterval(timer.current);
  }, [onboarded, refreshOverview]);

  const value = useMemo(() => ({ overview, refreshOverview }), [overview, refreshOverview]);
  return <SocialContext.Provider value={value}>{children}</SocialContext.Provider>;
}

export function useSocial() {
  return useContext(SocialContext) || { overview: EMPTY, refreshOverview: async () => null };
}
