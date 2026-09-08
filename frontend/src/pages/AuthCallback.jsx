import { useEffect, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { LoadingScreen } from "@/components/alexander/States";
import { useAuth } from "@/context/AuthContext";

export default function AuthCallback() {
  const location = useLocation();
  const navigate = useNavigate();
  const { exchangeGoogleSession } = useAuth();
  const processed = useRef(false);

  useEffect(() => {
    if (processed.current) return;
    processed.current = true;
    const sessionId = new URLSearchParams(location.hash.replace(/^#/, "")).get("session_id");
    if (!sessionId) {
      navigate("/login", { replace: true });
      return;
    }
    (async () => {
      try {
        const session = await exchangeGoogleSession(sessionId);
        window.history.replaceState({}, document.title, window.location.pathname);
        navigate(session?.account?.onboarding_status === "COMPLETED" ? "/dashboard" : "/onboarding", { replace: true });
      } catch {
        window.history.replaceState({}, document.title, window.location.pathname);
        navigate("/login", { replace: true });
      }
    })();
  }, [location.hash, navigate, exchangeGoogleSession]);

  return <LoadingScreen message="Verifying your Google sign-in…" />;
}
