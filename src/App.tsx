import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, PublicOnly, RequireAdmin, RequireAuth } from './lib/auth';
import { I18nProvider } from './lib/i18n';
import { AppLayout } from './components/shell/AppLayout';
import { LoginPage } from './screens/auth/LoginPage';
import { RegisterPage } from './screens/auth/RegisterPage';
import { OnboardingPage } from './screens/OnboardingPage';
import { DashboardPage } from './screens/DashboardPage';
import { DiscoverPage } from './screens/DiscoverPage';
import { LeadsPage } from './screens/leads/LeadsPage';
import { LeadDetailPage } from './screens/leads/LeadDetailPage';
import { ImportLeadsPage } from './screens/leads/ImportLeadsPage';
import { CampaignsPage } from './screens/campaigns/CampaignsPage';
import { NewCampaignPage } from './screens/campaigns/NewCampaignPage';
import { CampaignDetailPage } from './screens/campaigns/CampaignDetailPage';
import { CallsPage } from './screens/calls/CallsPage';
import { CallDetailPage } from './screens/calls/CallDetailPage';
import { TestCallPage } from './screens/calls/TestCallPage';
import { ProspectsPage } from './screens/ProspectsPage';
import { AnalyticsPage } from './screens/AnalyticsPage';
import { SettingsPage } from './screens/SettingsPage';
import { PlansPage } from './screens/PlansPage';
import { AdminPage } from './screens/AdminPage';

export default function App() {
  return (
    <I18nProvider>
      <AuthProvider>
        <BrowserRouter>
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
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  );
}
