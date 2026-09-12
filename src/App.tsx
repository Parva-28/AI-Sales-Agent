import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { MainLayout } from './components/layout/MainLayout';
import { RequireAuth } from './components/layout/RequireAuth';
import { RequireRole } from './components/layout/RequireRole';
import { SignInPage } from './pages/SignInPage';
import { OnboardingPage } from './pages/OnboardingPage';
import { OverviewPage } from './pages/OverviewPage';
import { LeadDiscoveryPage } from './pages/LeadDiscoveryPage';
import { LeadsPage } from './pages/LeadsPage';
import { LeadDetailPage } from './pages/LeadDetailPage';
import { VoiceCampaignSetupPage } from './pages/VoiceCampaignSetupPage';
import { CallOutcomePage } from './pages/CallOutcomePage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { ImportsExportsPage } from './pages/ImportsExportsPage';
import { IntegrationsPage } from './pages/IntegrationsPage';
import { SettingsPage } from './pages/SettingsPage';
import { AdminPage } from './pages/AdminPage';
import { TeamManagementPage } from './pages/TeamManagementPage';
import { MarketIntelligencePage } from './pages/MarketIntelligencePage';
import { RoadmapPage } from './pages/RoadmapPage';
import { PricingPage } from './pages/PricingPage';

export function App() {
  return (
    <Router>
      <Routes>
        {/* Auth & Onboarding Standalone Routes */}
        <Route path="/signin" element={<SignInPage />} />
        <Route path="/onboarding" element={<OnboardingPage />} />

        {/* Authenticated Shell Layout Routes */}
        <Route element={<RequireAuth />}>
          <Route element={<MainLayout />}>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<OverviewPage />} />
            <Route path="/discover" element={<LeadDiscoveryPage />} />
            <Route path="/leads" element={<LeadsPage />} />
            <Route path="/leads/:leadId" element={<LeadDetailPage />} />
            <Route path="/campaigns" element={<VoiceCampaignSetupPage />} />
            <Route path="/calls/:callId" element={<CallOutcomePage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/pricing" element={<PricingPage />} />
            <Route path="/imports-exports" element={<ImportsExportsPage />} />
            <Route path="/integrations" element={<IntegrationsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/market-intelligence" element={<MarketIntelligencePage />} />
            <Route path="/roadmap" element={<RoadmapPage />} />

            {/* Business & Admin Workspace */}
            <Route element={<RequireRole allowedRoles={['business', 'admin']} />}>
              <Route path="/team" element={<TeamManagementPage />} />
            </Route>

            {/* Admin-Only Workspace */}
            <Route element={<RequireRole allowedRoles={['admin']} />}>
              <Route path="/admin" element={<AdminPage />} />
            </Route>
          </Route>
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Router>
  );
}

export default App;
