import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router-dom';
import { AuthProvider, PublicOnly, RequireAdmin, RequireAuth } from './lib/auth';
import { I18nProvider } from './lib/i18n';
import { usePersona } from './lib/persona';
import { FullPageSpinner } from './components/ui/Common';
import { AppLayout } from './components/shell/AppLayout';
import { ErrorBoundary } from './components/shell/ErrorBoundary';

// Screens are code-split so the first paint stays small on phones (Capacitor builds).
const LoginPage = lazy(() => import('./screens/auth/LoginPage').then((m) => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./screens/auth/RegisterPage').then((m) => ({ default: m.RegisterPage })));
const OnboardingPage = lazy(() => import('./screens/OnboardingPage').then((m) => ({ default: m.OnboardingPage })));
const DashboardPage = lazy(() => import('./screens/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const IndividualDashboard = lazy(() =>
  import('./screens/individual/IndividualDashboard').then((m) => ({ default: m.IndividualDashboard }))
);
const MyProfilePage = lazy(() => import('./screens/individual/MyProfilePage').then((m) => ({ default: m.MyProfilePage })));
const TalentSearchPage = lazy(() => import('./screens/talent/TalentSearchPage').then((m) => ({ default: m.TalentSearchPage })));
const MatchesPage = lazy(() => import('./screens/matches/MatchesPage').then((m) => ({ default: m.MatchesPage })));
const MatchDetailPage = lazy(() => import('./screens/matches/MatchDetailPage').then((m) => ({ default: m.MatchDetailPage })));
const MeetingsPage = lazy(() => import('./screens/MeetingsPage').then((m) => ({ default: m.MeetingsPage })));
const DiscoverPage = lazy(() => import('./screens/DiscoverPage').then((m) => ({ default: m.DiscoverPage })));
const LeadsPage = lazy(() => import('./screens/leads/LeadsPage').then((m) => ({ default: m.LeadsPage })));
const LeadDetailPage = lazy(() => import('./screens/leads/LeadDetailPage').then((m) => ({ default: m.LeadDetailPage })));
const ImportLeadsPage = lazy(() => import('./screens/leads/ImportLeadsPage').then((m) => ({ default: m.ImportLeadsPage })));
const CampaignsPage = lazy(() => import('./screens/campaigns/CampaignsPage').then((m) => ({ default: m.CampaignsPage })));
const NewCampaignPage = lazy(() => import('./screens/campaigns/NewCampaignPage').then((m) => ({ default: m.NewCampaignPage })));
const CampaignDetailPage = lazy(() => import('./screens/campaigns/CampaignDetailPage').then((m) => ({ default: m.CampaignDetailPage })));
const CallsPage = lazy(() => import('./screens/calls/CallsPage').then((m) => ({ default: m.CallsPage })));
const CallOutcomesPage = lazy(() => import('./screens/calls/CallOutcomesPage').then((m) => ({ default: m.CallOutcomesPage })));
const CallDetailPage = lazy(() => import('./screens/calls/CallDetailPage').then((m) => ({ default: m.CallDetailPage })));
const TestCallPage = lazy(() => import('./screens/calls/TestCallPage').then((m) => ({ default: m.TestCallPage })));
const ProspectsPage = lazy(() => import('./screens/ProspectsPage').then((m) => ({ default: m.ProspectsPage })));
const AnalyticsPage = lazy(() => import('./screens/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage })));
const ApprovalsPage = lazy(() => import('./screens/ApprovalsPage').then((m) => ({ default: m.ApprovalsPage })));
const SettingsPage = lazy(() => import('./screens/SettingsPage').then((m) => ({ default: m.SettingsPage })));
const PlansPage = lazy(() => import('./screens/PlansPage').then((m) => ({ default: m.PlansPage })));
const AdminPage = lazy(() => import('./screens/AdminPage').then((m) => ({ default: m.AdminPage })));
const PrivacyPage = lazy(() => import('./screens/PrivacyPage').then((m) => ({ default: m.PrivacyPage })));
const BookingPage = lazy(() => import('./screens/public/BookingPage').then((m) => ({ default: m.BookingPage })));

/** The dashboard, the lead list and the nav all differ by interface. */
function PersonaDashboard() {
  const { individual } = usePersona();
  return individual ? <IndividualDashboard /> : <DashboardPage />;
}

function IndividualOnly() {
  const { individual } = usePersona();
  return individual ? <Outlet /> : <Navigate to="/dashboard" replace />;
}

function CompanyOnly() {
  const { individual } = usePersona();
  return individual ? <Navigate to="/dashboard" replace /> : <Outlet />;
}

export default function App() {
  return (
    <I18nProvider>
      <AuthProvider>
        <BrowserRouter>
          <ErrorBoundary>
            <Suspense fallback={<FullPageSpinner />}>
              <Routes>
              <Route path="/privacy" element={<PrivacyPage />} />
              {/* Opened by a prospect from the booking text: public, no session. */}
              <Route path="/b/:token" element={<BookingPage />} />
              <Route element={<PublicOnly />}>
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
              </Route>
              <Route element={<RequireAuth />}>
                <Route path="/onboarding" element={<OnboardingPage />} />

                {/* Platform admin gets its own shell, not a page inside the workspace app. */}
                <Route element={<RequireAdmin />}>
                  <Route element={<AppLayout variant="admin" />}>
                    <Route path="/admin" element={<AdminPage />} />
                  </Route>
                </Route>

                <Route element={<AppLayout />}>
                  <Route path="/dashboard" element={<PersonaDashboard />} />
                  <Route path="/discover" element={<DiscoverPage />} />
                  <Route path="/leads" element={<LeadsPage />} />
                  <Route path="/leads/import" element={<ImportLeadsPage />} />
                  <Route path="/leads/:leadId" element={<LeadDetailPage />} />
                  <Route path="/matches" element={<MatchesPage />} />
                  <Route path="/matches/:matchId" element={<MatchDetailPage />} />
                  <Route path="/meetings" element={<MeetingsPage />} />

                  <Route element={<IndividualOnly />}>
                    <Route path="/my-profile" element={<MyProfilePage />} />
                  </Route>

                  <Route element={<CompanyOnly />}>
                    <Route path="/talent" element={<TalentSearchPage />} />
                    <Route path="/campaigns" element={<CampaignsPage />} />
                    <Route path="/campaigns/new" element={<NewCampaignPage />} />
                    <Route path="/campaigns/:campaignId" element={<CampaignDetailPage />} />
                    <Route path="/prospects" element={<ProspectsPage />} />
                    <Route path="/analytics" element={<AnalyticsPage />} />
                    <Route path="/approvals" element={<ApprovalsPage />} />
                  </Route>

                  <Route path="/calls" element={<CallsPage />} />
                  <Route path="/call-outcomes" element={<CallOutcomesPage />} />
                  <Route path="/calls/:callId" element={<CallDetailPage />} />
                  <Route path="/test-call" element={<TestCallPage />} />
                  <Route path="/settings" element={<SettingsPage />} />
                  <Route path="/plans" element={<PlansPage />} />
                </Route>
              </Route>
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </Suspense>
          </ErrorBoundary>
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  );
}
