import React, { useState, useEffect } from 'react';
import { 
  Check, 
  Sparkles, 
  Zap, 
  ShieldCheck, 
  Users, 
  PhoneCall, 
  Building2, 
  ArrowRight, 
  CheckCircle2
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { apiAdapter } from '../services/apiAdapter';
import type { TenantPlan } from '../types';

interface PlanDetails {
  id: TenantPlan;
  name: string;
  badge?: string;
  customerModel: string;
  monthlyPrice: number;
  annualPrice: number;
  priceLabel?: string;
  priceSubtitle: string;
  targetAudience: string;
  tagline: string;
  whatTheyReceive: string[];
  popular?: boolean;
  ctaText: string;
  ctaVariant: 'brand' | 'outline' | 'secondary';
  limits: {
    leadsPerMonth: string;
    voiceMinutes: string;
    seats: string;
    aiEngine: string;
  };
}

export const PricingPage: React.FC = () => {
  const [billingCycle, setBillingCycle] = useState<'monthly' | 'annually'>('monthly');
  const [currentPlan, setCurrentPlan] = useState<TenantPlan>('Business Growth');
  const [selectedPlanForUpgrade, setSelectedPlanForUpgrade] = useState<PlanDetails | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isUpgrading, setIsUpgrading] = useState(false);
  const [upgradeSuccess, setUpgradeSuccess] = useState<string | null>(null);

  // Load current plan from apiAdapter
  useEffect(() => {
    apiAdapter.getOrgBilling().then((b) => {
      if (b?.planTier) {
        setCurrentPlan(b.planTier);
      }
    });
  }, []);

  const plans: PlanDetails[] = [
    {
      id: 'Individual Free',
      name: 'Individual Free',
      customerModel: 'B2C acquisition',
      monthlyPrice: 0,
      annualPrice: 0,
      priceLabel: 'Free',
      priceSubtitle: 'Forever free for exploring intent signals',
      targetAudience: 'Solo Consultants & Independent Researchers',
      tagline: 'Start qualifying real opportunities with basic AI tools',
      whatTheyReceive: [
        'Limited leads and trial AI credits',
        '25 public intent lead discoveries / mo',
        '10 trial AI voice minutes included',
        'Standard 4-dimension fit scoring',
        'Basic CSV data export',
        'Community support & documentation'
      ],
      ctaText: 'Current Free Tier',
      ctaVariant: 'outline',
      limits: {
        leadsPerMonth: '25 leads / mo',
        voiceMinutes: '10 trial mins',
        seats: '1 Seat',
        aiEngine: 'Standard Groq/Gemini'
      }
    },
    {
      id: 'Individual Pro',
      name: 'Individual Pro',
      customerModel: 'B2C subscription',
      monthlyPrice: 49,
      annualPrice: 39,
      priceSubtitle: 'Billed monthly or $468 annually',
      targetAudience: 'Independent Sales Consultants & High-Output Closers',
      tagline: 'Personal workspace, scoring and voice credits',
      whatTheyReceive: [
        'Personal workspace, scoring and voice credits',
        '250 verified high-intent leads / mo',
        '100 autonomous voice qualification mins',
        'Real-time Multilingual Voice (Sarvam / Groq)',
        'Explainable AI Opportunity Fit breakdown',
        'CRM Webhook & JSON export automation',
        'Standard email & chat support'
      ],
      ctaText: 'Upgrade to Pro',
      ctaVariant: 'outline',
      limits: {
        leadsPerMonth: '250 leads / mo',
        voiceMinutes: '100 voice mins / mo',
        seats: '1 Seat',
        aiEngine: 'LPU Ultra-low latency'
      }
    },
    {
      id: 'Business Growth',
      name: 'Business Growth',
      badge: 'Most Popular',
      popular: true,
      customerModel: 'B2B SaaS',
      monthlyPrice: 499,
      annualPrice: 399,
      priceSubtitle: 'Billed monthly or $4,788 annually',
      targetAudience: 'B2B Tech Consultancies & Fast-Scaling Sales Teams',
      tagline: '10 seats, team management and 500 voice minutes',
      whatTheyReceive: [
        '10 seats, team management and 500 voice minutes',
        '1,500 qualified buying-intent leads / mo',
        'Shared organization team roster & lead routing',
        'Custom ICP prompts & vertical anchor tuning',
        'Live Sarvam multilingual AI caller (Hindi, Tamil, etc.)',
        'HubSpot, Salesforce & Zapier integrations',
        'Priority SLA support (4h response)'
      ],
      ctaText: 'Switch to Growth',
      ctaVariant: 'brand',
      limits: {
        leadsPerMonth: '1,500 leads / mo',
        voiceMinutes: '500 pooled voice mins',
        seats: '10 Team Seats',
        aiEngine: 'Dedicated Model Router'
      }
    },
    {
      id: 'Business Enterprise',
      name: 'Business Enterprise',
      badge: 'B2B Custom',
      customerModel: 'B2B contract',
      monthlyPrice: 1999,
      annualPrice: 1699,
      priceLabel: 'From $1,999',
      priceSubtitle: 'Annual contract tailored to your enterprise volume',
      targetAudience: 'Large IT Consultancies, Staffing & Systems Integrators',
      tagline: 'Higher limits, governance, support and integrations',
      whatTheyReceive: [
        'Higher limits, governance, support and integrations',
        'Unlimited discovered leads & custom crawlers',
        'Custom voice minute pools (3,000+ mins)',
        'Enterprise SSO / SAML & Granular RBAC',
        'SOC2 & HIPAA compliant data handling',
        'Dedicated Solutions Architect & custom SIP/PSTN trunking',
        '24/7 dedicated support with 99.9% uptime SLA'
      ],
      ctaText: 'Contact Sales / Contract',
      ctaVariant: 'secondary',
      limits: {
        leadsPerMonth: 'Custom / Unlimited',
        voiceMinutes: 'Custom pooled pool',
        seats: 'Unlimited Seats',
        aiEngine: 'Private VPC LLM / Dedicated'
      }
    }
  ];

  const handleOpenUpgrade = (plan: PlanDetails) => {
    setSelectedPlanForUpgrade(plan);
    setIsModalOpen(true);
    setUpgradeSuccess(null);
  };

  const handleConfirmUpgrade = async () => {
    if (!selectedPlanForUpgrade) return;
    setIsUpgrading(true);
    try {
      // Simulate API update
      await new Promise((r) => setTimeout(r, 900));
      setCurrentPlan(selectedPlanForUpgrade.id);
      setUpgradeSuccess(`Successfully transitioned workspace to ${selectedPlanForUpgrade.name}!`);
      setTimeout(() => {
        setIsModalOpen(false);
        setIsUpgrading(false);
        setUpgradeSuccess(null);
      }, 1400);
    } catch {
      setIsUpgrading(false);
    }
  };

  return (
    <div className="space-y-10 pb-16 max-w-7xl mx-auto">
      {/* Page Header */}
      <div className="text-center max-w-3xl mx-auto space-y-4 pt-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-600 text-xs font-bold uppercase tracking-wider">
          <Sparkles className="w-3.5 h-3.5" /> Proposed Commercial Model & Illustrative Pricing
        </div>
        
        <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 tracking-tight">
          Intelligent AI Sales Automation for Every Stage
        </h1>
        
        <p className="text-base text-slate-500 leading-relaxed">
          From solo consultants discovering public signals to mid-market consultancies qualifying multi-million dollar contracts with multilingual autonomous voice.
        </p>

        {/* Monthly vs Annual Toggle */}
        <div className="pt-2 flex items-center justify-center gap-3">
          <span className={`text-xs font-bold ${billingCycle === 'monthly' ? 'text-slate-900' : 'text-slate-400'}`}>
            Monthly Billing
          </span>
          <button
            type="button"
            onClick={() => setBillingCycle(billingCycle === 'monthly' ? 'annually' : 'monthly')}
            className="w-14 h-7 bg-slate-200 rounded-full p-1 transition-colors relative focus-ring cursor-pointer hover:bg-slate-300"
            aria-label="Toggle billing cycle"
          >
            <div
              className={`w-5 h-5 bg-brand rounded-full transition-transform shadow-md ${
                billingCycle === 'annually' ? 'translate-x-7 bg-blue-600' : 'translate-x-0'
              }`}
            />
          </button>
          <span className={`text-xs font-bold flex items-center gap-1.5 ${billingCycle === 'annually' ? 'text-slate-900' : 'text-slate-400'}`}>
            Annual Contract
            <span className="bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-extrabold px-2 py-0.5 rounded-full">
              Save ~20%
            </span>
          </span>
        </div>
      </div>

      {/* 4 Main Commercial Tier Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 items-stretch">
        {plans.map((plan) => {
          const isCurrent = currentPlan === plan.id;
          const displayPrice =
            plan.priceLabel ||
            `$${billingCycle === 'annually' ? plan.annualPrice : plan.monthlyPrice}`;

          return (
            <div
              key={plan.id}
              className={`relative rounded-3xl transition-all duration-200 flex flex-col justify-between ${
                plan.popular
                  ? 'bg-white border-2 border-blue-600 shadow-xl shadow-blue-500/10 ring-4 ring-blue-500/5'
                  : 'bg-white border border-slate-200/80 hover:border-slate-300 hover:shadow-lg'
              }`}
            >
              {/* Popular Badge */}
              {plan.badge && (
                <div className="absolute -top-3.5 left-1/2 -translate-x-1/2 z-10">
                  <span className="bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-[11px] font-bold uppercase tracking-wider py-1 px-3.5 rounded-full shadow-sm">
                    {plan.badge}
                  </span>
                </div>
              )}

              {/* Card Header & Content */}
              <div className="p-6 sm:p-7 space-y-6 flex-1 flex flex-col">
                <div>
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-[11px] font-extrabold uppercase tracking-wider text-slate-400">
                      {plan.customerModel}
                    </span>
                    {isCurrent && (
                      <span className="text-[10px] font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">
                        Active Plan
                      </span>
                    )}
                  </div>
                  <h3 className="text-xl font-bold text-slate-900">{plan.name}</h3>
                  <p className="text-xs text-slate-500 mt-1 line-clamp-2 min-h-[32px]">
                    {plan.targetAudience}
                  </p>
                </div>

                {/* Price Display */}
                <div className="border-y border-slate-100 py-4 my-1">
                  <div className="flex items-baseline gap-1">
                    <span className="text-3xl sm:text-4xl font-black text-slate-900 tracking-tight num-mono">
                      {displayPrice}
                    </span>
                    {plan.monthlyPrice > 0 && !plan.priceLabel && (
                      <span className="text-xs text-slate-500 font-medium">/month</span>
                    )}
                  </div>
                  <span className="text-[11px] text-slate-400 block mt-1">
                    {plan.priceSubtitle}
                  </span>
                </div>

                {/* Tagline / Summary Box */}
                <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                  <span className="text-[11px] font-bold text-slate-700 block">
                    What they receive:
                  </span>
                  <p className="text-xs text-slate-600 font-medium mt-0.5">
                    {plan.tagline}
                  </p>
                </div>

                {/* Features List */}
                <div className="space-y-3 flex-1">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 block">
                    Key Features & Allowances
                  </span>
                  <ul className="space-y-2.5">
                    {plan.whatTheyReceive.map((feat, idx) => (
                      <li key={idx} className="flex items-start gap-2.5 text-xs text-slate-600">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                        <span className="leading-snug">{feat}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Specs / Hard Limits Pill Grid */}
                <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-100">
                  <div className="bg-slate-50/80 p-2 rounded-xl text-center">
                    <span className="text-[10px] text-slate-400 block uppercase font-bold">Leads</span>
                    <span className="text-xs font-bold text-slate-800">{plan.limits.leadsPerMonth}</span>
                  </div>
                  <div className="bg-slate-50/80 p-2 rounded-xl text-center">
                    <span className="text-[10px] text-slate-400 block uppercase font-bold">Voice Min</span>
                    <span className="text-xs font-bold text-slate-800">{plan.limits.voiceMinutes}</span>
                  </div>
                </div>
              </div>

              {/* Action Button */}
              <div className="p-6 pt-0">
                <Button
                  variant={isCurrent ? 'outline' : plan.ctaVariant}
                  className={`w-full font-bold text-xs py-3 rounded-2xl ${
                    plan.popular && !isCurrent
                      ? 'bg-blue-600 hover:bg-blue-700 text-white shadow-md shadow-blue-600/20'
                      : ''
                  }`}
                  disabled={isCurrent}
                  onClick={() => handleOpenUpgrade(plan)}
                >
                  {isCurrent ? (
                    <span className="flex items-center gap-1.5">
                      <Check className="w-4 h-4 text-emerald-600" /> Current Plan
                    </span>
                  ) : (
                    <span className="flex items-center gap-1.5">
                      {plan.ctaText} <ArrowRight className="w-3.5 h-3.5" />
                    </span>
                  )}
                </Button>
              </div>
            </div>
          );
        })}
      </div>

      {/* 5th Plan: Usage Add-ons (Metered / Both) */}
      <Card elevated padding="lg" className="rounded-3xl border-slate-200/90 bg-gradient-to-r from-slate-900 to-[#111625] text-white">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-8">
          <div className="space-y-4 max-w-2xl">
            <div className="flex items-center gap-2.5">
              <span className="px-3 py-1 rounded-full bg-white/10 text-emerald-400 border border-white/10 text-xs font-bold uppercase tracking-wider">
                Usage Add-Ons
              </span>
              <span className="text-xs text-slate-300 font-semibold">
                Customer Model: <span className="text-white font-bold">Both (Individual & Business)</span>
              </span>
              <span className="text-xs text-slate-300 font-semibold">
                Proposed Price: <span className="text-emerald-400 font-bold">Metered</span>
              </span>
            </div>

            <div>
              <h2 className="text-2xl font-black tracking-tight text-white">
                Metered Additional Calls, AI Processing & Deep Enrichment
              </h2>
              <p className="text-slate-300 text-sm mt-1 leading-relaxed">
                Scale dynamically when your pipeline expands. Avoid hard bottlenecks by activating pay-as-you-go consumption billed directly at wholesale rate cards.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
              <div className="bg-white/5 border border-white/10 p-3.5 rounded-2xl">
                <div className="flex items-center gap-2 text-slate-300 text-xs font-bold mb-1">
                  <PhoneCall className="w-4 h-4 text-blue-400" /> Voice Minutes
                </div>
                <div className="text-lg font-black text-white num-mono">$0.18 <span className="text-xs text-slate-400 font-normal">/ min</span></div>
                <span className="text-[10px] text-slate-400">Sarvam TTS/STT + Groq LLM qualification turn</span>
              </div>

              <div className="bg-white/5 border border-white/10 p-3.5 rounded-2xl">
                <div className="flex items-center gap-2 text-slate-300 text-xs font-bold mb-1">
                  <Zap className="w-4 h-4 text-amber-400" /> AI Opportunity Fit
                </div>
                <div className="text-lg font-black text-white num-mono">$0.04 <span className="text-xs text-slate-400 font-normal">/ scan</span></div>
                <span className="text-[10px] text-slate-400">Explainable 4-dimension scoring & recommendation</span>
              </div>

              <div className="bg-white/5 border border-white/10 p-3.5 rounded-2xl">
                <div className="flex items-center gap-2 text-slate-300 text-xs font-bold mb-1">
                  <Users className="w-4 h-4 text-emerald-400" /> Additional Seats
                </div>
                <div className="text-lg font-black text-white num-mono">$29 <span className="text-xs text-slate-400 font-normal">/ user / mo</span></div>
                <span className="text-[10px] text-slate-400">Collaborative rep workspace & CRM audit sync</span>
              </div>
            </div>
          </div>

          <div className="shrink-0 flex flex-col items-start lg:items-end gap-3">
            <div className="text-left lg:text-right">
              <span className="text-xs text-slate-400 block font-medium">Over-Quota Auto Top-up</span>
              <span className="text-sm font-bold text-emerald-400">Zero Interruption Guard</span>
            </div>
            <Button
              variant="outline"
              className="bg-white text-slate-950 hover:bg-slate-100 font-bold text-xs py-3 px-6 rounded-2xl border-transparent"
              onClick={() => alert('Metered billing settings can be adjusted in your Workspace Settings tab.')}
            >
              Configure Metered Limits
            </Button>
          </div>
        </div>
      </Card>

      {/* Detailed Commercial Model Comparison Matrix */}
      <div className="space-y-4 pt-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-200 pb-4">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Commercial Model & Deliverables Breakdown</h3>
            <p className="text-xs text-slate-500">Summary table of customer models, proposed prices, and core deliverables</p>
          </div>
          <span className="text-xs font-semibold text-slate-500 bg-slate-100 px-3 py-1 rounded-full w-fit">
            Slide Reference: Proposed Commercial Model
          </span>
        </div>

        <div className="overflow-x-auto bg-white rounded-3xl border border-slate-200 shadow-sm">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/80 font-bold text-slate-700 uppercase tracking-wider text-[11px]">
                <th className="p-4 sm:px-6">Customer Tier</th>
                <th className="p-4">Customer Model</th>
                <th className="p-4">Proposed Price</th>
                <th className="p-4 sm:pr-6">What They Receive</th>
                <th className="p-4 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-600">
              <tr className="hover:bg-slate-50/60 transition-colors">
                <td className="p-4 sm:px-6 font-bold text-slate-900">Individual Free</td>
                <td className="p-4 font-medium text-slate-700">B2C acquisition</td>
                <td className="p-4 font-bold text-slate-900">Free</td>
                <td className="p-4 sm:pr-6 font-medium">Limited leads and trial AI credits</td>
                <td className="p-4 text-right">
                  <span className="text-[10px] font-bold bg-slate-100 text-slate-600 px-2.5 py-1 rounded-full">Available</span>
                </td>
              </tr>
              <tr className="hover:bg-slate-50/60 transition-colors">
                <td className="p-4 sm:px-6 font-bold text-slate-900">Individual Pro</td>
                <td className="p-4 font-medium text-slate-700">B2C subscription</td>
                <td className="p-4 font-bold text-slate-900">$49/month</td>
                <td className="p-4 sm:pr-6 font-medium">Personal workspace, scoring and voice credits</td>
                <td className="p-4 text-right">
                  <span className="text-[10px] font-bold bg-blue-50 text-blue-700 px-2.5 py-1 rounded-full">Available</span>
                </td>
              </tr>
              <tr className="hover:bg-blue-50/40 bg-blue-50/10 transition-colors">
                <td className="p-4 sm:px-6 font-bold text-blue-900 flex items-center gap-1.5">
                  Business Growth <span className="text-[10px] bg-blue-600 text-white px-1.5 py-0.5 rounded font-bold">Current</span>
                </td>
                <td className="p-4 font-medium text-blue-800">B2B SaaS</td>
                <td className="p-4 font-bold text-blue-950">$499/month</td>
                <td className="p-4 sm:pr-6 font-medium text-slate-800">10 seats, team management and 500 voice minutes</td>
                <td className="p-4 text-right">
                  <span className="text-[10px] font-bold bg-emerald-100 text-emerald-800 px-2.5 py-1 rounded-full">Active</span>
                </td>
              </tr>
              <tr className="hover:bg-slate-50/60 transition-colors">
                <td className="p-4 sm:px-6 font-bold text-slate-900">Business Enterprise</td>
                <td className="p-4 font-medium text-slate-700">B2B contract</td>
                <td className="p-4 font-bold text-slate-900">From $1,999/month</td>
                <td className="p-4 sm:pr-6 font-medium">Higher limits, governance, support and integrations</td>
                <td className="p-4 text-right">
                  <span className="text-[10px] font-bold bg-purple-50 text-purple-700 px-2.5 py-1 rounded-full">Custom Contract</span>
                </td>
              </tr>
              <tr className="hover:bg-slate-50/60 transition-colors">
                <td className="p-4 sm:px-6 font-bold text-slate-900">Usage add-ons</td>
                <td className="p-4 font-medium text-slate-700">Both</td>
                <td className="p-4 font-bold text-slate-900">Metered</td>
                <td className="p-4 sm:pr-6 font-medium">Additional calls, AI processing and enrichment</td>
                <td className="p-4 text-right">
                  <span className="text-[10px] font-bold bg-amber-50 text-amber-700 px-2.5 py-1 rounded-full">Metered</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* Enterprise & Security Highlights */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-4">
        <Card padding="md" className="rounded-3xl border-slate-200/80 bg-white">
          <div className="w-10 h-10 rounded-2xl bg-blue-50 text-blue-600 flex items-center justify-center mb-3">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <h4 className="text-sm font-bold text-slate-900">Compliant Public Discovery</h4>
          <p className="text-xs text-slate-500 mt-1 leading-relaxed">
            All intent signals are ingested exclusively from public sources, APIs and authorized customer feeds in strict accordance with anti-spam and privacy standards.
          </p>
        </Card>

        <Card padding="md" className="rounded-3xl border-slate-200/80 bg-white">
          <div className="w-10 h-10 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-3">
            <Zap className="w-5 h-5" />
          </div>
          <h4 className="text-sm font-bold text-slate-900">LPU Ultra-Low Latency Voice</h4>
          <p className="text-xs text-slate-500 mt-1 leading-relaxed">
            Powered by Groq LPU inference combined with Sarvam multilingual voice models for natural, uninterrupted sub-second qualification dialogs.
          </p>
        </Card>

        <Card padding="md" className="rounded-3xl border-slate-200/80 bg-white">
          <div className="w-10 h-10 rounded-2xl bg-purple-50 text-purple-600 flex items-center justify-center mb-3">
            <Building2 className="w-5 h-5" />
          </div>
          <h4 className="text-sm font-bold text-slate-900">Seamless Human Closer Hand-off</h4>
          <p className="text-xs text-slate-500 mt-1 leading-relaxed">
            Every call ends with timestamped transcripts, explainable fit reasoning, and auto-populated CRM payload ready for your account executives to close.
          </p>
        </Card>
      </div>

      {/* Upgrade Simulation Modal */}
      {selectedPlanForUpgrade && (
        <Modal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          title={`Switch to ${selectedPlanForUpgrade.name}`}
          subtitle={`Commercial Model: ${selectedPlanForUpgrade.customerModel}`}
          maxWidth="max-w-lg"
          footer={
            <div className="flex items-center justify-end gap-3 w-full">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIsModalOpen(false)}
                disabled={isUpgrading}
              >
                Cancel
              </Button>
              <Button
                variant="brand"
                size="sm"
                onClick={handleConfirmUpgrade}
                isLoading={isUpgrading}
              >
                Confirm Plan Transition
              </Button>
            </div>
          }
        >
          <div className="space-y-4 py-2">
            {upgradeSuccess ? (
              <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
                {upgradeSuccess}
              </div>
            ) : (
              <>
                <div className="p-4 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-between">
                  <div>
                    <span className="text-xs text-slate-500 block">Proposed Price</span>
                    <span className="text-xl font-bold text-slate-900 num-mono">
                      {selectedPlanForUpgrade.priceLabel || `$${billingCycle === 'annually' ? selectedPlanForUpgrade.annualPrice : selectedPlanForUpgrade.monthlyPrice}/mo`}
                    </span>
                  </div>
                  <Badge variant="brand">{selectedPlanForUpgrade.customerModel}</Badge>
                </div>

                <div className="space-y-2">
                  <span className="text-xs font-bold text-slate-700 block">What you receive:</span>
                  <div className="p-3 bg-blue-50/50 rounded-xl border border-blue-100 text-xs text-slate-700 font-medium">
                    {selectedPlanForUpgrade.tagline}
                  </div>
                </div>

                <div className="space-y-1.5 text-xs text-slate-500">
                  <div className="flex justify-between py-1 border-b border-slate-100">
                    <span>Target Customer:</span>
                    <span className="font-semibold text-slate-800">{selectedPlanForUpgrade.targetAudience}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-100">
                    <span>Voice Minutes Allowance:</span>
                    <span className="font-semibold text-slate-800">{selectedPlanForUpgrade.limits.voiceMinutes}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-100">
                    <span>Team Seats:</span>
                    <span className="font-semibold text-slate-800">{selectedPlanForUpgrade.limits.seats}</span>
                  </div>
                </div>

                <p className="text-[11px] text-slate-400 italic">
                  * Note: In this hackathon demo, plan updates immediately adjust the simulated quotas and permissions in your local workspace session.
                </p>
              </>
            )}
          </div>
        </Modal>
      )}
    </div>
  );
};
