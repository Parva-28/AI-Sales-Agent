import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { VERTICAL_ANCHOR } from '../config/constants';
import {
  CheckCircle2,
  ArrowRight,
  ArrowLeft,
  Building2,
  Boxes,
  Users,
  Volume2,
  Sparkles,
  Loader2,
  ShieldCheck
} from 'lucide-react';

export const OnboardingPage: React.FC = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingIndex, setProcessingIndex] = useState(0);

  // Form State initialized with Vertical Anchor
  const [companyName, setCompanyName] = useState(VERTICAL_ANCHOR.companyName);
  const [website, setWebsite] = useState("https://futurrizon-it.example");
  const [industry, setIndustry] = useState("IT Services & Enterprise Consulting");
  const [companySize, setCompanySize] = useState("51-200");

  const [language, setLanguage] = useState<'en' | 'hi'>('en');
  const [voiceTone, setVoiceTone] = useState("Professional, concise and consultative");

  const processingSteps = [
    "Analyzing company profile and core services...",
    "Building SharePoint & Microsoft 365 service-intent model...",
    "Preparing compliant discovery connectors...",
    "Workspace ready!"
  ];

  const handleFinishOnboarding = () => {
    setIsProcessing(true);
    let idx = 0;
    const interval = setInterval(() => {
      idx++;
      setProcessingIndex(idx);
      if (idx >= processingSteps.length - 1) {
        clearInterval(interval);
        setTimeout(() => {
          navigate('/dashboard');
        }, 1000);
      }
    }, 1200);
  };

  return (
    <div className="min-h-screen bg-canvas p-6 flex flex-col justify-center max-w-3xl mx-auto font-sans">
      {/* Top Header */}
      <div className="text-center space-y-2 mb-8">
        <Badge variant="brand" size="sm" icon={<ShieldCheck className="w-3.5 h-3.5" />}>
          Hackathon Setup Wizard
        </Badge>
        <h1 className="text-2xl font-bold text-text-primary tracking-tight">
          Configure Your AI Sales Workspace
        </h1>
        <p className="text-xs text-text-secondary">
          Step {step} of 5 · Configured for IT Services (SharePoint & Microsoft 365 Anchor)
        </p>

        {/* Step Indicator */}
        <div className="flex items-center justify-center gap-2 pt-3">
          {[1, 2, 3, 4, 5].map((s) => (
            <div
              key={s}
              className={`h-1.5 rounded-full transition-all duration-300 ${
                s === step
                  ? 'w-12 bg-brand'
                  : s < step
                  ? 'w-6 bg-evidence'
                  : 'w-6 bg-border-hairline'
              }`}
            />
          ))}
        </div>
      </div>

      <Card padding="lg" elevated className="space-y-6">
        {/* STEP 1: Company Profile */}
        {step === 1 && (
          <div className="space-y-4">
            <div className="flex items-center gap-2 border-b border-border-hairline pb-3">
              <Building2 className="w-5 h-5 text-brand" />
              <h2 className="text-base font-semibold text-text-primary">Step 1: Company Profile</h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-semibold text-text-primary mb-1">Company Name</label>
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
                />
              </div>
              <div>
                <label className="block font-semibold text-text-primary mb-1">Company Website</label>
                <input
                  type="text"
                  value={website}
                  onChange={(e) => setWebsite(e.target.value)}
                  className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
                />
              </div>
              <div>
                <label className="block font-semibold text-text-primary mb-1">Industry</label>
                <input
                  type="text"
                  value={industry}
                  onChange={(e) => setIndustry(e.target.value)}
                  className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
                />
              </div>
              <div>
                <label className="block font-semibold text-text-primary mb-1">Company Size</label>
                <select
                  value={companySize}
                  onChange={(e) => setCompanySize(e.target.value)}
                  className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
                >
                  <option value="11-50">11-50 employees</option>
                  <option value="51-200">51-200 employees</option>
                  <option value="201-500">201-500 employees</option>
                </select>
              </div>
            </div>
          </div>
        )}

        {/* STEP 2: Products & Services */}
        {step === 2 && (
          <div className="space-y-4">
            <div className="flex items-center gap-2 border-b border-border-hairline pb-3">
              <Boxes className="w-5 h-5 text-brand" />
              <h2 className="text-base font-semibold text-text-primary">Step 2: Core Offerings</h2>
            </div>

            <div className="space-y-3">
              {VERTICAL_ANCHOR.services.map((srv, idx) => (
                <div key={idx} className="p-3 bg-canvas border border-border-hairline rounded-card flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-evidence" />
                    <span className="font-semibold text-text-primary">{srv}</span>
                  </div>
                  <Badge variant="brand" size="sm">Preloaded</Badge>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* STEP 3: Ideal Customer Profile */}
        {step === 3 && (
          <div className="space-y-4">
            <div className="flex items-center gap-2 border-b border-border-hairline pb-3">
              <Users className="w-5 h-5 text-brand" />
              <h2 className="text-base font-semibold text-text-primary">Step 3: Ideal Customer Profile (ICP)</h2>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-3 bg-canvas border border-border-hairline rounded-card space-y-1">
                <span className="font-semibold text-text-primary block">Target Buyer Titles:</span>
                <p className="text-text-secondary">Head of Digital Workplace, CIO, Director of IT Infrastructure, VP of Technology</p>
              </div>
              <div className="p-3 bg-canvas border border-border-hairline rounded-card space-y-1">
                <span className="font-semibold text-text-primary block">Target Industries:</span>
                <p className="text-text-secondary">Business Services, Healthcare, Logistics, Financial Services, Retail</p>
              </div>
            </div>
          </div>
        )}

        {/* STEP 4: Outreach Preferences */}
        {step === 4 && (
          <div className="space-y-4">
            <div className="flex items-center gap-2 border-b border-border-hairline pb-3">
              <Volume2 className="w-5 h-5 text-brand" />
              <h2 className="text-base font-semibold text-text-primary">Step 4: AI Voice Preferences</h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-semibold text-text-primary mb-1">Primary Voice Language</label>
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value as any)}
                  className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
                >
                  <option value="en">English (UK/US)</option>
                  <option value="hi">Hindi (Proof of Concept)</option>
                </select>
              </div>

              <div>
                <label className="block font-semibold text-text-primary mb-1">Voice Agent Tone</label>
                <select
                  value={voiceTone}
                  onChange={(e) => setVoiceTone(e.target.value)}
                  className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
                >
                  <option value="Professional, concise and consultative">Professional & Consultative</option>
                  <option value="Direct & Technical">Direct & Technical</option>
                </select>
              </div>
            </div>
          </div>
        )}

        {/* STEP 5: Review & Workspace Setup */}
        {step === 5 && (
          <div className="space-y-6">
            <div className="flex items-center gap-2 border-b border-border-hairline pb-3">
              <Sparkles className="w-5 h-5 text-brand" />
              <h2 className="text-base font-semibold text-text-primary">Step 5: Workspace Ready</h2>
            </div>

            {!isProcessing ? (
              <div className="space-y-4 text-xs">
                <div className="p-4 bg-brand-tint/40 border border-brand/20 rounded-card space-y-2">
                  <h3 className="font-semibold text-brand text-sm">{companyName} Workspace</h3>
                  <p className="text-text-secondary">
                    Configured for <strong>SharePoint Online</strong> & <strong>Microsoft 365</strong> discovery connectors.
                  </p>
                </div>
              </div>
            ) : (
              <div className="py-8 space-y-4 text-center">
                <Loader2 className="w-8 h-8 text-brand animate-spin mx-auto" />
                <h3 className="text-sm font-semibold text-text-primary">
                  {processingSteps[processingIndex]}
                </h3>
                <div className="w-full max-w-md mx-auto bg-canvas h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-brand h-full transition-all duration-500"
                    style={{ width: `${((processingIndex + 1) / processingSteps.length) * 100}%` }}
                  />
                </div>
              </div>
            )}
          </div>
        )}

        {/* Action Controls */}
        <div className="flex items-center justify-between border-t border-border-hairline pt-4">
          {step > 1 && !isProcessing ? (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setStep(step - 1)}
              leftIcon={<ArrowLeft className="w-3.5 h-3.5" />}
            >
              Back
            </Button>
          ) : <div />}

          {step < 5 ? (
            <Button
              variant="brand"
              size="sm"
              onClick={() => setStep(step + 1)}
              rightIcon={<ArrowRight className="w-3.5 h-3.5" />}
            >
              Next Step
            </Button>
          ) : !isProcessing ? (
            <Button
              variant="brand"
              size="lg"
              onClick={handleFinishOnboarding}
              rightIcon={<Sparkles className="w-4 h-4" />}
            >
              Create AI Sales Workspace
            </Button>
          ) : null}
        </div>
      </Card>
    </div>
  );
};
