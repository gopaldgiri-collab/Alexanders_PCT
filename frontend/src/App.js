import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { AppShell } from "@/components/alexander/AppShell";
import { LoadingScreen } from "@/components/alexander/States";
import Landing from "@/pages/Landing";
import Login from "@/pages/Login";
import Register from "@/pages/Register";
import ForgotPassword from "@/pages/ForgotPassword";
import ResetPassword from "@/pages/ResetPassword";
import Onboarding from "@/pages/Onboarding";
import Dashboard from "@/pages/Dashboard";
import Profile from "@/pages/Profile";
import Wallet from "@/pages/Wallet";
import Settings from "@/pages/Settings";
import ComingSoon from "@/pages/ComingSoon";
import Marketplace from "@/pages/Marketplace";
import AssetDetail from "@/pages/AssetDetail";
import MyAssets from "@/pages/MyAssets";
import World from "@/pages/World";
import CountryPage from "@/pages/CountryPage";
import CityPage from "@/pages/CityPage";
import WorldNode from "@/pages/WorldNode";
import MyHome from "@/pages/MyHome";
import Citizens from "@/pages/Citizens";
import CitizenProfilePage from "@/pages/CitizenProfilePage";
import Messages from "@/pages/Messages";
import NotificationsPage from "@/pages/NotificationsPage";
import Work from "@/pages/Work";
import Skills from "@/pages/Skills";
import Products from "@/pages/Products";
import Business from "@/pages/Business";
import BusinessCreate from "@/pages/BusinessCreate";
import BusinessProfile from "@/pages/BusinessProfile";
import BusinessDashboard from "@/pages/BusinessDashboard";
import MyBusinesses from "@/pages/MyBusinesses";
import NotFound from "@/pages/NotFound";
import AuthCallback from "@/pages/AuthCallback";
import { SocialProvider } from "@/context/SocialContext";
import { NAV_MODULES } from "@/constants/navigation";
import "@/App.css";

function RequireAuth({ children }) {
  const { session, loading } = useAuth();
  const location = useLocation();
  if (loading || session === null) return <LoadingScreen />;
  if (!session) return <Navigate to="/login" replace state={{ from: location }} />;
  return children;
}

function RequireOnboarded({ children }) {
  const { session } = useAuth();
  if (session?.account?.onboarding_status !== "COMPLETED") return <Navigate to="/onboarding" replace />;
  return <AppShell>{children}</AppShell>;
}

function GuestOnly({ children }) {
  const { session, loading } = useAuth();
  if (loading || session === null) return <LoadingScreen />;
  if (session) {
    return <Navigate to={session.account?.onboarding_status === "COMPLETED" ? "/dashboard" : "/onboarding"} replace />;
  }
  return children;
}

function OnboardingRoute() {
  const { session } = useAuth();
  if (session?.account?.onboarding_status === "COMPLETED") return <Navigate to="/dashboard" replace />;
  return <Onboarding />;
}

const lockedModules = NAV_MODULES.filter((m) => !m.enabled);

function AppRoutes() {
  const location = useLocation();
  if (location.hash?.includes("session_id=")) return <AuthCallback />;

  return (
    <Routes>
      <Route path="/" element={<GuestOnly><Landing /></GuestOnly>} />
      <Route path="/login" element={<GuestOnly><Login /></GuestOnly>} />
      <Route path="/register" element={<GuestOnly><Register /></GuestOnly>} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/onboarding" element={<RequireAuth><OnboardingRoute /></RequireAuth>} />
      <Route path="/dashboard" element={<RequireAuth><RequireOnboarded><Dashboard /></RequireOnboarded></RequireAuth>} />
      <Route path="/profile" element={<RequireAuth><RequireOnboarded><Profile /></RequireOnboarded></RequireAuth>} />
      <Route path="/wallet" element={<RequireAuth><RequireOnboarded><Wallet /></RequireOnboarded></RequireAuth>} />
      <Route path="/market" element={<RequireAuth><RequireOnboarded><Marketplace /></RequireOnboarded></RequireAuth>} />
      <Route path="/market/asset/:assetId" element={<RequireAuth><RequireOnboarded><AssetDetail /></RequireOnboarded></RequireAuth>} />
      <Route path="/assets" element={<RequireAuth><RequireOnboarded><MyAssets /></RequireOnboarded></RequireAuth>} />
      <Route path="/world" element={<RequireAuth><RequireOnboarded><World /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/country/:countryId" element={<RequireAuth><RequireOnboarded><CountryPage /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/city/:cityId" element={<RequireAuth><RequireOnboarded><CityPage /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/district/:nodeId" element={<RequireAuth><RequireOnboarded><WorldNode level="district" /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/place/:nodeId" element={<RequireAuth><RequireOnboarded><WorldNode level="place" /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/building/:nodeId" element={<RequireAuth><RequireOnboarded><WorldNode level="building" /></RequireOnboarded></RequireAuth>} />
      <Route path="/my-home" element={<RequireAuth><RequireOnboarded><MyHome /></RequireOnboarded></RequireAuth>} />
      <Route path="/citizens" element={<RequireAuth><RequireOnboarded><Citizens /></RequireOnboarded></RequireAuth>} />
      <Route path="/citizen/:alexanderId" element={<RequireAuth><RequireOnboarded><CitizenProfilePage /></RequireOnboarded></RequireAuth>} />
      <Route path="/messages" element={<RequireAuth><RequireOnboarded><Messages /></RequireOnboarded></RequireAuth>} />
      <Route path="/notifications" element={<RequireAuth><RequireOnboarded><NotificationsPage /></RequireOnboarded></RequireAuth>} />
      <Route path="/work" element={<RequireAuth><RequireOnboarded><Work /></RequireOnboarded></RequireAuth>} />
      <Route path="/skills" element={<RequireAuth><RequireOnboarded><Skills /></RequireOnboarded></RequireAuth>} />
      <Route path="/products" element={<RequireAuth><RequireOnboarded><Products /></RequireOnboarded></RequireAuth>} />
      <Route path="/business" element={<RequireAuth><RequireOnboarded><Business /></RequireOnboarded></RequireAuth>} />
      <Route path="/business/new" element={<RequireAuth><RequireOnboarded><BusinessCreate /></RequireOnboarded></RequireAuth>} />
      <Route path="/business/mine" element={<RequireAuth><RequireOnboarded><MyBusinesses /></RequireOnboarded></RequireAuth>} />
      <Route path="/business/:businessId" element={<RequireAuth><RequireOnboarded><BusinessProfile /></RequireOnboarded></RequireAuth>} />
      <Route path="/business/:businessId/manage" element={<RequireAuth><RequireOnboarded><BusinessDashboard /></RequireOnboarded></RequireAuth>} />
      <Route path="/create" element={<Navigate to="/products" replace />} />
      <Route path="/social" element={<Navigate to="/citizens" replace />} />
      <Route path="/settings" element={<RequireAuth><RequireOnboarded><Settings /></RequireOnboarded></RequireAuth>} />
      {lockedModules.map((m) => (
        <Route key={m.id} path={m.path}
          element={<RequireAuth><RequireOnboarded><ComingSoon /></RequireOnboarded></RequireAuth>} />
      ))}
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <SocialProvider>
          <AppRoutes />
          <Toaster theme="dark" position="top-right"
            toastOptions={{ style: { background: "rgba(15,15,20,0.96)", border: "1px solid rgba(212,175,55,0.25)", color: "#f8fafc" } }} />
        </SocialProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
