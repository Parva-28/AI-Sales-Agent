import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import type { CallRecord } from '../types';
import { apiAdapter } from '../services/apiAdapter';
import { COMPLETED_DEMO_CALL } from '../mocks/mockCalls';
import {
  CheckCircle2,
  Clock,
  Code,
  ArrowLeft,
  Sparkles,
  Volume2,
  Play,
  Calendar
} from 'lucide-react';

export const CallOutcomePage: React.FC = () => {
  const { callId } = useParams<{ callId: string }>();
  const navigate = useNavigate();
  const [call, setCall] = useState<CallRecord | null>(null);
  const [isCrmModalOpen, setIsCrmModalOpen] = useState(false);

  useEffect(() => {
    async function loadCall() {
      const found = await apiAdapter.getCallById(callId || 'call_001');
      setCall(found || COMPLETED_DEMO_CALL);
    }
    loadCall();
  }, [callId]);

  if (!call) return <div className="p-12 text-center text-xs text-text-muted">Loading call outcome...</div>;

  return (
    <div className="space-y-6">
      {/* Back Button & Header */}
      <div className="flex items-center justify-between border-b border-border-hairline pb-4">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => navigate('/dashboard')}
          leftIcon={<ArrowLeft className="w-3.5 h-3.5" />}
          className="text-xs"
        >
          Return to Overview Dashboard
        </Button>

        <div className="flex items-center gap-2">
          <Badge variant="muted" size="sm">Saved call outcome</Badge>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setIsCrmModalOpen(true)}
            leftIcon={<Code className="w-3.5 h-3.5 text-brand" />}
            className="text-xs"
          >
            View CRM-Ready Payload
          </Button>
        </div>
      </div>

      {/* TOP CALL OUTCOME SUMMARY CARD */}
      <Card padding="lg" elevated className="space-y-6 border-t-4 border-t-brand">
        <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <Badge variant="success" size="md" icon={<CheckCircle2 className="w-3.5 h-3.5" />}>
                {call.outcome}
              </Badge>
              <Badge variant="brand" size="sm">
                Sentiment: {call.sentiment}
              </Badge>
              <span className="num-mono text-xs text-text-muted flex items-center gap-1">
                <Clock className="w-3.5 h-3.5" />
                Duration: {Math.floor(call.duration_seconds / 60)}m {call.duration_seconds % 60}s
              </span>
            </div>

            <h1 className="text-xl font-bold text-text-primary tracking-tight">
              AI Qualification Call Outcome: {call.prospect_name}
            </h1>
            <p className="text-xs text-text-secondary">
              Company: <strong className="text-text-primary">{call.company_name}</strong> · Agent: {call.agent_name} (Consultative Persona)
            </p>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <Button
              variant="brand"
              size="md"
              leftIcon={<Calendar className="w-4 h-4" />}
              onClick={() => setIsCrmModalOpen(true)}
            >
              Review handoff payload
            </Button>
          </div>
        </div>

        <div className="grid md:grid-cols-2 gap-4">
          <div className="rounded-ctrl bg-evidence-tint border border-evidence/20 p-5 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-evidence">Supporting evidence</p>
            <p className="text-sm text-text-primary leading-relaxed">{call.next_best_action_reasoning}</p>
          </div>
          <div className="rounded-ctrl bg-brand-tint border border-brand/20 p-5 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-brand">Next action</p>
            <p className="text-sm font-semibold text-text-primary leading-relaxed">{call.next_best_action}</p>
          </div>
        </div>

        {/* Audio Player Placeholder */}
        <div className="p-4 bg-canvas border border-border-hairline rounded-card flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button className="w-9 h-9 rounded-full bg-brand text-slate-950 font-bold flex items-center justify-center hover:bg-brand-hover transition-all shadow-xs focus-ring">
              <Play className="w-4 h-4 ml-0.5 fill-slate-950" />
            </button>
            <div>
              <span className="text-xs font-semibold text-text-primary block">
                Call Recording Playback (Maya & {call.prospect_name})
              </span>
              <span className="num-mono text-[11px] text-text-muted">
                00:00 / 02:14 · 16kHz HD Voice Sample
              </span>
            </div>
          </div>

          {/* Audio Waveform Graphic */}
          <div className="flex items-center gap-1 h-6 hidden sm:flex">
            {[30, 50, 80, 40, 90, 100, 60, 40, 70, 90, 50, 30, 60, 40].map((h, i) => (
              <span key={i} className="w-1 bg-brand/40 rounded-full" style={{ height: `${h}%` }} />
            ))}
          </div>
        </div>
      </Card>

      {/* EXPLAINABLE NEXT-BEST ACTION & QUALIFICATION SUMMARY */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Columns: Next Action & Transcript */}
        <div className="lg:col-span-2 space-y-6">
          {/* Next Best Action Card (Explainable AI) */}
          <Card padding="md" className="space-y-3 bg-brand-tint/30 border-brand/20">
            <div className="flex items-center justify-between border-b border-brand/15 pb-2">
              <h3 className="text-xs font-semibold text-brand uppercase tracking-wider flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-brand" />
                AI Recommended Next-Best Action
              </h3>
              <Badge variant="brand" size="sm">High Priority</Badge>
            </div>

            <div className="space-y-1.5">
              <h4 className="text-sm font-semibold text-text-primary">
                {call.next_best_action}
              </h4>
              <p className="text-xs text-text-secondary leading-relaxed">
                <strong>Why:</strong> {call.next_best_action_reasoning}
              </p>
            </div>
          </Card>

          {/* AI Executive Summary Card */}
          <Card padding="md" className="space-y-3">
            <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider border-b border-border-hairline pb-2">
              AI Call Executive Summary
            </h3>
            <p className="text-xs text-text-primary leading-relaxed p-3 bg-canvas border border-border-hairline rounded-ctrl">
              "{call.summary}"
            </p>
          </Card>

          {/* Full Call Transcript Timeline */}
          <Card padding="md" className="space-y-4">
            <div className="flex items-center justify-between border-b border-border-hairline pb-3">
              <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-2">
                <Volume2 className="w-4 h-4 text-brand" />
                Verified Call Transcript Timeline
              </h3>
              <span className="num-mono text-[11px] text-text-muted">
                {call.transcript.length} Utterances
              </span>
            </div>

            <div className="space-y-3">
              {call.transcript.map((line, i) => (
                <div
                  key={i}
                  className={`p-3 rounded-card text-xs space-y-1 border ${
                    line.speaker === 'agent'
                      ? 'bg-brand-tint/30 border-brand/15 ml-0 mr-6'
                      : line.isObjection
                      ? 'bg-warning-tint/60 border-warning/30 ml-6 mr-0'
                      : 'bg-canvas border-border-hairline ml-6 mr-0'
                  }`}
                >
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-semibold text-text-primary">
                      {line.speaker === 'agent' ? 'Maya (AI Agent)' : call.prospect_name}
                    </span>
                    <span className="num-mono text-text-muted">{line.timestamp}</span>
                  </div>
                  <p className="demo-caption text-sm text-text-primary leading-relaxed">{line.text}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Right Column: Extracted BANT Qualification Data */}
        <div className="space-y-6">
          <Card padding="md" className="space-y-4">
            <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider border-b border-border-hairline pb-2">
              Extracted Qualification Parameters
            </h3>

            <div className="space-y-3 text-xs">
              <div className="p-3 bg-canvas border border-border-hairline rounded-card space-y-1">
                <span className="text-[11px] text-text-muted block font-medium">Validated Need</span>
                <span className="font-semibold text-text-primary block">
                  {call.qualification.need}
                </span>
              </div>

              <div className="p-3 bg-canvas border border-border-hairline rounded-card space-y-1">
                <span className="text-[11px] text-text-muted block font-medium">Timeline Urgency</span>
                <span className="font-semibold text-text-primary block">
                  {call.qualification.timeline}
                </span>
              </div>

              <div className="p-3 bg-canvas border border-border-hairline rounded-card space-y-1">
                <span className="text-[11px] text-text-muted block font-medium">Budget Status</span>
                <span className="font-semibold text-text-primary block">
                  {call.qualification.budget}
                </span>
              </div>

              <div className="p-3 bg-canvas border border-border-hairline rounded-card space-y-1">
                <span className="text-[11px] text-text-muted block font-medium">Decision Process</span>
                <span className="font-semibold text-text-primary block">
                  {call.qualification.decisionProcess}
                </span>
              </div>
            </div>
          </Card>
        </div>
      </div>

      {/* CRM Payload Modal */}
      <Modal
        isOpen={isCrmModalOpen}
        onClose={() => setIsCrmModalOpen(false)}
        title="CRM-Ready Payload Preview"
        subtitle="JSON representation generated for CRM sync (HubSpot / Salesforce / Webhook)"
      >
        <pre className="p-4 bg-canvas border border-border-hairline rounded-ctrl num-mono text-xs text-text-primary overflow-x-auto">
          {JSON.stringify(call.crmPayload || call, null, 2)}
        </pre>
      </Modal>
    </div>
  );
};
