import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { AppShell } from "@/components/alexander/AppShell";
import { LoadingScreen } from "@/components/alexander/States";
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
import MarketingHome from "@/pages/marketing/Home";
import MarketingHowItWorks from "@/pages/marketing/HowItWorks";
import MarketingWorld from "@/pages/marketing/WorldPublic";
import MarketingProperties from "@/pages/marketing/Properties";
import MarketingBusiness from "@/pages/marketing/BusinessPublic";
import MarketingEconomy from "@/pages/marketing/Economy";
import MarketingLife from "@/pages/marketing/Life";
import MarketingCitizens from "@/pages/marketing/CitizensPublic";
import MarketingAbout from "@/pages/marketing/About";
import MarketingFaq from "@/pages/marketing/Faq";
import MarketingContact from "@/pages/marketing/Contact";
import MarketingLegal from "@/pages/marketing/LegalPage";
import AuthCallback from "@/pages/AuthCallback";
import Discover from "@/pages/Discover";
import Connections from "@/pages/Connections";
import PersonProfile from "@/pages/PersonProfile";
import MyProfile from "@/pages/MyProfile";
import { Experiences, ExperienceDetail } from "@/pages/Experiences";
import MarketingFeaturePage from "@/pages/marketing/FeaturePage";
import { CityHub, InterestHub, PublicExperience, SeoLanding } from "@/pages/marketing/SeoPages";
import Join from "@/pages/marketing/Join";
import Invite from "@/pages/Invite";
import AdminInvites from "@/pages/AdminInvites";
import AdminSafety from "@/pages/AdminSafety";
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
  // Finishing onboarding lands people straight in Discover: "Discover your first people".
  if (session?.account?.onboarding_status === "COMPLETED") return <Navigate to="/discover" replace />;
  return <Onboarding />;
}

/**
 * Some paths are shared between the public website and the game (/world,
 * /business, /citizens). A visitor sees the marketing page; an authenticated
 * citizen keeps the existing game module, untouched.
 */
function PublicOrApp({ marketing, children }) {
  const { session, loading } = useAuth();
  if (loading || session === null) return <LoadingScreen />;
  if (session) return <RequireOnboarded>{children}</RequireOnboarded>;
  return marketing;
}

const lockedModules = NAV_MODULES.filter((m) => !m.enabled);

function AppRoutes() {
  const location = useLocation();
  if (location.hash?.includes("session_id=")) return <AuthCallback />;

  return (
    <Routes>
      {/* Public marketing website (alexanders.life). Authenticated citizens are
          sent straight into the world by GuestOnly. */}
      <Route path="/" element={<GuestOnly><MarketingHome /></GuestOnly>} />
      {/* The legacy game landing is superseded by the social-first public home. */}
      <Route path="/welcome" element={<Navigate to="/" replace />} />
      <Route path="/how-it-works" element={<MarketingHowItWorks />} />
      <Route path="/properties" element={<MarketingProperties />} />
      <Route path="/economy" element={<MarketingEconomy />} />
      <Route path="/life" element={<MarketingLife />} />
      <Route path="/about" element={<MarketingAbout />} />
      <Route path="/faq" element={<MarketingFaq />} />
      <Route path="/meet-people" element={<SeoLanding page="meet-people" />} />
      <Route path="/make-friends" element={<SeoLanding page="make-friends" />} />
      <Route path="/travel-friends" element={<SeoLanding page="travel-friends" />} />
      <Route path="/activity-partners" element={<SeoLanding page="activity-partners" />} />
      <Route path="/social-discovery" element={<SeoLanding page="social-discovery" />} />
      <Route path="/people/:city" element={<CityHub />} />
      <Route path="/dating/:city" element={<CityHub dating />} />
      <Route path="/interests/:slug" element={<InterestHub />} />
      <Route path="/e/:experienceId" element={<PublicExperience />} />
      <Route path="/join/:code" element={<Join />} />
      <Route path="/contact" element={<MarketingContact />} />
      <Route path="/terms" element={<MarketingLegal page="terms" />} />
      <Route path="/privacy" element={<MarketingLegal page="privacy" />} />
      <Route path="/digital-economy-disclaimer" element={<MarketingLegal page="disclaimer" />} />
      <Route path="/login" element={<GuestOnly><Login /></GuestOnly>} />
      <Route path="/register" element={<GuestOnly><Register /></GuestOnly>} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/onboarding" element={<RequireAuth><OnboardingRoute /></RequireAuth>} />
      <Route path="/dashboard" element={<RequireAuth><RequireOnboarded><Dashboard /></RequireOnboarded></RequireAuth>} />
      <Route path="/profile" element={<RequireAuth><RequireOnboarded><MyProfile /></RequireOnboarded></RequireAuth>} />
      <Route path="/invite" element={<RequireAuth><RequireOnboarded><Invite /></RequireOnboarded></RequireAuth>} />
      <Route path="/profile/identity" element={<RequireAuth><RequireOnboarded><Profile /></RequireOnboarded></RequireAuth>} />
      <Route path="/discover" element={<PublicOrApp marketing={<MarketingFeaturePage page="discover" />}><Discover /></PublicOrApp>} />
      <Route path="/dating" element={<PublicOrApp marketing={<MarketingFeaturePage page="dating" />}><Navigate to="/discover?mode=DATE" replace /></PublicOrApp>} />
      <Route path="/friendship" element={<PublicOrApp marketing={<MarketingFeaturePage page="friendship" />}><Navigate to="/discover?mode=CONNECT" replace /></PublicOrApp>} />
      <Route path="/experiences" element={<PublicOrApp marketing={<MarketingFeaturePage page="experiences" />}><Experiences /></PublicOrApp>} />
      <Route path="/experiences/:experienceId" element={<RequireAuth><RequireOnboarded><ExperienceDetail /></RequireOnboarded></RequireAuth>} />
      <Route path="/admin/safety" element={<RequireAuth><RequireOnboarded><AdminSafety /></RequireOnboarded></RequireAuth>} />
      <Route path="/admin/invites" element={<RequireAuth><RequireOnboarded><AdminInvites /></RequireOnboarded></RequireAuth>} />
      <Route path="/connections" element={<RequireAuth><RequireOnboarded><Connections /></RequireOnboarded></RequireAuth>} />
      <Route path="/person/:alexanderId" element={<RequireAuth><RequireOnboarded><PersonProfile /></RequireOnboarded></RequireAuth>} />
      <Route path="/wallet" element={<RequireAuth><RequireOnboarded><Wallet /></RequireOnboarded></RequireAuth>} />
      <Route path="/market" element={<RequireAuth><RequireOnboarded><Marketplace /></RequireOnboarded></RequireAuth>} />
      <Route path="/market/asset/:assetId" element={<RequireAuth><RequireOnboarded><AssetDetail /></RequireOnboarded></RequireAuth>} />
      <Route path="/assets" element={<RequireAuth><RequireOnboarded><MyAssets /></RequireOnboarded></RequireAuth>} />
      <Route path="/world" element={<PublicOrApp marketing={<MarketingWorld />}><World /></PublicOrApp>} />
      <Route path="/world/country/:countryId" element={<RequireAuth><RequireOnboarded><CountryPage /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/city/:cityId" element={<RequireAuth><RequireOnboarded><CityPage /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/district/:nodeId" element={<RequireAuth><RequireOnboarded><WorldNode level="district" /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/place/:nodeId" element={<RequireAuth><RequireOnboarded><WorldNode level="place" /></RequireOnboarded></RequireAuth>} />
      <Route path="/world/building/:nodeId" element={<RequireAuth><RequireOnboarded><WorldNode level="building" /></RequireOnboarded></RequireAuth>} />
      <Route path="/my-home" element={<RequireAuth><RequireOnboarded><MyHome /></RequireOnboarded></RequireAuth>} />
      <Route path="/citizens" element={<PublicOrApp marketing={<MarketingCitizens />}><Citizens /></PublicOrApp>} />
      <Route path="/citizen/:alexanderId" element={<RequireAuth><RequireOnboarded><PersonProfile /></RequireOnboarded></RequireAuth>} />
      <Route path="/citizen/:alexanderId/life" element={<RequireAuth><RequireOnboarded><CitizenProfilePage /></RequireOnboarded></RequireAuth>} />
      <Route path="/messages" element={<RequireAuth><RequireOnboarded><Messages /></RequireOnboarded></RequireAuth>} />
      <Route path="/notifications" element={<RequireAuth><RequireOnboarded><NotificationsPage /></RequireOnboarded></RequireAuth>} />
      <Route path="/work" element={<RequireAuth><RequireOnboarded><Work /></RequireOnboarded></RequireAuth>} />
      <Route path="/skills" element={<RequireAuth><RequireOnboarded><Skills /></RequireOnboarded></RequireAuth>} />
      <Route path="/products" element={<RequireAuth><RequireOnboarded><Products /></RequireOnboarded></RequireAuth>} />
      <Route path="/business" element={<PublicOrApp marketing={<MarketingBusiness />}><Business /></PublicOrApp>} />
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
          <Toaster theme="light" position="top-center"
            toastOptions={{ style: { background: "#ffffff", border: "1px solid rgba(200,162,74,0.35)", color: "#1a1509", borderRadius: "16px" } }} />
        </SocialProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
