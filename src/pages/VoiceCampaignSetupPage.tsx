import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { DemoBadge } from '../components/ui/DemoBadge';
import { VoiceCallSimulator } from '../components/voice/VoiceCallSimulator';
import { INITIAL_LEADS } from '../mocks/seedLeads';
import { voiceService } from '../services/voiceService';
import type { Lead } from '../types';
import {
  PhoneCall,
  ShieldCheck,
  Edit3,
  Sparkles
} from 'lucide-react';

export const VoiceCampaignSetupPage: React.FC = () => {
  const [selectedLead] = useState<Lead>(INITIAL_LEADS[0]); // Elena Carter
  const [language, setLanguage] = useState<'en' | 'hi'>('en');
  const [scriptStarted, setScriptStarted] = useState(false);
  const [voiceReady, setVoiceReady] = useState<boolean | null>(null);

  const [questions, setQuestions] = useState([
    "What is your target timeline for retiring legacy document systems?",
    "Do you have existing budget allocated for SharePoint Online consulting?",
    "Are you open to a 30-minute technical scope consultation this week?"
  ]);

  useEffect(() => {
    voiceService.getStatus().then((status) => setVoiceReady(status.configured));
  }, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-border-hairline pb-4">
        <div>
          <h2 className="text-base font-semibold text-text-primary tracking-tight">
            Voice Qualification Campaign Setup
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Configure Maya (AI Sales Agent) for consultative prospect outreach
          </p>
        </div>

        <div className="flex items-center gap-2">
          {voiceReady === null ? (
            <Badge variant="muted" size="sm">Checking Voice Engine…</Badge>
          ) : voiceReady ? (
            <Badge variant="success" size="sm" icon={<Sparkles className="w-3 h-3" />}>
              Live Voice AI Ready
            </Badge>
          ) : (
            <Badge variant="muted" size="sm">Simulated Mode — Sarvam/Groq not configured</Badge>
          )}
          <DemoBadge label="Outbound Call Test" />
        </div>
      </div>

      {!scriptStarted ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left 2 Columns: Lead Selection & Script Editor */}
          <div className="lg:col-span-2 space-y-6">
            {/* Selected Lead Summary */}
            <Card padding="md" className="space-y-3">
              <div className="flex items-center justify-between border-b border-border-hairline pb-2.5">
                <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider">
                  Target Prospect Selected
                </h3>
                <Badge variant="evidence" size="sm">
                  Top Fit Lead (92/100)
                </Badge>
              </div>

              <div className="flex items-start justify-between">
                <div>
                  <h4 className="text-sm font-semibold text-text-primary">{selectedLead.name}</h4>
                  <p className="text-xs text-text-secondary">
                    {selectedLead.title} at <strong>{selectedLead.company.name}</strong>
                  </p>
                  <p className="text-xs text-text-muted mt-1">
                    Requirement: SharePoint Online setup & Microsoft 365 migration
                  </p>
                </div>

                <div className="text-right num-mono">
                  <span className="text-xs text-text-muted block">Outreach Readiness</span>
                  <span className="text-sm font-bold text-brand">{selectedLead.outreachReadiness.score}%</span>
                </div>
              </div>
            </Card>

            {/* Editable Script Preview */}
            <Card padding="md" className="space-y-4">
              <div className="flex items-center justify-between border-b border-border-hairline pb-3">
                <div>
                  <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
                    <Edit3 className="w-4 h-4 text-brand" />
                    AI Qualification Script & Questions
                  </h3>
                  <p className="text-xs text-text-secondary">
                    Maya uses these questions to qualify intent without sounding pushy
                  </p>
                </div>
              </div>

              <div className="space-y-3 text-xs">
                {questions.map((q, idx) => (
                  <div key={idx} className="space-y-1">
                    <label className="font-semibold text-text-primary block">
                      Qualifying Question {idx + 1}:
                    </label>
                    <input
                      type="text"
                      value={q}
                      onChange={(e) => {
                        const newQ = [...questions];
                        newQ[idx] = e.target.value;
                        setQuestions(newQ);
                      }}
                      className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring text-xs"
                    />
                  </div>
                ))}
              </div>
            </Card>

            {/* Compliance & Consent Notice */}
            <div className="p-4 bg-canvas border border-border-hairline rounded-card flex items-start gap-3 text-xs text-text-secondary">
              <ShieldCheck className="w-4 h-4 text-evidence shrink-0 mt-0.5" />
              <div>
                <span className="font-semibold text-text-primary block">
                  {voiceReady ? 'Live Call Consent Notice' : 'Hackathon Compliance & Consent Notice'}
                </span>
                {voiceReady
                  ? 'This call uses your microphone and a real AI voice pipeline (Sarvam + Groq). Only proceed with consenting participants.'
                  : 'Outbound calls run deterministically in-memory for this hackathon video demonstration. Consent notices and team-owned test numbers are active.'}
              </div>
            </div>
          </div>

          {/* Right Column: Parameters & Launch Button */}
          <div className="space-y-6">
            <Card padding="md" className="space-y-4">
              <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider border-b border-border-hairline pb-2">
                Agent Parameters
              </h3>

              <div className="space-y-3 text-xs">
                <div>
                  <label className="block font-semibold text-text-primary mb-1">
                    Primary Language
                  </label>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value as any)}
                    className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
                  >
                    <option value="en">English (UK/US)</option>
                    <option value="hi">{voiceReady ? 'Hindi (with English code-switching)' : 'Hindi (Proof of Concept)'}</option>
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-text-primary mb-1">
                    Voice Agent Persona
                  </label>
                  <div className="p-2.5 bg-canvas border border-border-hairline rounded-ctrl font-medium text-text-primary">
                    Maya · Consultative Solutions Specialist
                  </div>
                </div>
              </div>

              <div className="pt-2">
                <Button
                  variant="brand"
                  size="lg"
                  className="w-full"
                  leftIcon={<PhoneCall className="w-4 h-4" />}
                  onClick={() => setScriptStarted(true)}
                >
                  {voiceReady ? 'Launch Live Qualification Call' : 'Launch Qualification Simulator'}
                </Button>
              </div>
            </Card>
          </div>
        </div>
      ) : (
        <VoiceCallSimulator lead={selectedLead} qualifyingQuestions={questions} initialLanguage={language} />
      )}
    </div>
  );
};
