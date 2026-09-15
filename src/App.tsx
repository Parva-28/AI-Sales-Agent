import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, PublicOnly, RequireAdmin, RequireAuth } from './lib/auth';
import { I18nProvider } from './lib/i18n';
import { FullPageSpinner } from './components/ui/Common';
import { AppLayout } from './components/shell/AppLayout';

// Screens are code-split so the first paint stays small on phones (Capacitor builds).
const LoginPage = lazy(() => import('./screens/auth/LoginPage').then((m) => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./screens/auth/RegisterPage').then((m) => ({ default: m.RegisterPage })));
const OnboardingPage = lazy(() => import('./screens/OnboardingPage').then((m) => ({ default: m.OnboardingPage })));
const DashboardPage = lazy(() => import('./screens/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const DiscoverPage = lazy(() => import('./screens/DiscoverPage').then((m) => ({ default: m.DiscoverPage })));
const LeadsPage = lazy(() => import('./screens/leads/LeadsPage').then((m) => ({ default: m.LeadsPage })));
const LeadDetailPage = lazy(() => import('./screens/leads/LeadDetailPage').then((m) => ({ default: m.LeadDetailPage })));
const ImportLeadsPage = lazy(() => import('./screens/leads/ImportLeadsPage').then((m) => ({ default: m.ImportLeadsPage })));
const CampaignsPage = lazy(() => import('./screens/campaigns/CampaignsPage').then((m) => ({ default: m.CampaignsPage })));
const NewCampaignPage = lazy(() => import('./screens/campaigns/NewCampaignPage').then((m) => ({ default: m.NewCampaignPage })));
const CampaignDetailPage = lazy(() => import('./screens/campaigns/CampaignDetailPage').then((m) => ({ default: m.CampaignDetailPage })));
const CallsPage = lazy(() => import('./screens/calls/CallsPage').then((m) => ({ default: m.CallsPage })));
const CallDetailPage = lazy(() => import('./screens/calls/CallDetailPage').then((m) => ({ default: m.CallDetailPage })));
const TestCallPage = lazy(() => import('./screens/calls/TestCallPage').then((m) => ({ default: m.TestCallPage })));
const ProspectsPage = lazy(() => import('./screens/ProspectsPage').then((m) => ({ default: m.ProspectsPage })));
const AnalyticsPage = lazy(() => import('./screens/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage })));
const SettingsPage = lazy(() => import('./screens/SettingsPage').then((m) => ({ default: m.SettingsPage })));
const PlansPage = lazy(() => import('./screens/PlansPage').then((m) => ({ default: m.PlansPage })));
const AdminPage = lazy(() => import('./screens/AdminPage').then((m) => ({ default: m.AdminPage })));

export default function App() {
  return (
    <I18nProvider>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<FullPageSpinner />}>
            <Routes>
              <Route element={<PublicOnly />}>
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
              </Route>
              <Route element={<RequireAuth />}>
                <Route path="/onboarding" element={<OnboardingPage />} />
                <Route element={<AppLayout />}>
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/discover" element={<DiscoverPage />} />
                  <Route path="/leads" element={<LeadsPage />} />
                  <Route path="/leads/import" element={<ImportLeadsPage />} />
                  <Route path="/leads/:leadId" element={<LeadDetailPage />} />
                  <Route path="/campaigns" element={<CampaignsPage />} />
                  <Route path="/campaigns/new" element={<NewCampaignPage />} />
                  <Route path="/campaigns/:campaignId" element={<CampaignDetailPage />} />
                  <Route path="/calls" element={<CallsPage />} />
                  <Route path="/calls/:callId" element={<CallDetailPage />} />
                  <Route path="/test-call" element={<TestCallPage />} />
                  <Route path="/prospects" element={<ProspectsPage />} />
                  <Route path="/analytics" element={<AnalyticsPage />} />
                  <Route path="/settings" element={<SettingsPage />} />
                  <Route path="/plans" element={<PlansPage />} />
                  <Route element={<RequireAdmin />}>
                    <Route path="/admin" element={<AdminPage />} />
                  </Route>
                </Route>
              </Route>
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  );
}
