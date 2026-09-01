import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { MainLayout } from './components/layout/MainLayout';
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
import { MarketIntelligencePage } from './pages/MarketIntelligencePage';
import { RoadmapPage } from './pages/RoadmapPage';

export function App() {
  return (
    <Router>
      <Routes>
        {/* Auth & Onboarding Standalone Routes */}
        <Route path="/signin" element={<SignInPage />} />
        <Route path="/onboarding" element={<OnboardingPage />} />

        {/* Persistent Shell Layout Routes */}
        <Route element={<MainLayout />}>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<OverviewPage />} />
          <Route path="/discover" element={<LeadDiscoveryPage />} />
          <Route path="/leads" element={<LeadsPage />} />
          <Route path="/leads/:leadId" element={<LeadDetailPage />} />
          <Route path="/campaigns" element={<VoiceCampaignSetupPage />} />
          <Route path="/calls/:callId" element={<CallOutcomePage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/imports-exports" element={<ImportsExportsPage />} />
          <Route path="/integrations" element={<IntegrationsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="/market-intelligence" element={<MarketIntelligencePage />} />
          <Route path="/roadmap" element={<RoadmapPage />} />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Router>
  );
}

export default App;
