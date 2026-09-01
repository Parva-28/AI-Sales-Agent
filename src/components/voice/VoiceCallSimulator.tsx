import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../ui/Card';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import type { Lead, CallRecord } from '../../types';
import { DEMO_SIMULATED_CALL_STEPS, HINDI_DEMO_TRANSCRIPT } from '../../mocks/mockCalls';
import { apiAdapter } from '../../services/apiAdapter';
import {
  PhoneCall,
  UserCheck,
  Volume2,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Languages
} from 'lucide-react';

export interface VoiceCallSimulatorProps {
  lead: Lead;
  onCallCompleted?: (call: CallRecord) => void;
}

export const VoiceCallSimulator: React.FC<VoiceCallSimulatorProps> = ({
  lead,
  onCallCompleted
}) => {
  const navigate = useNavigate();
  const [stepIndex, setStepIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [language, setLanguage] = useState<'en' | 'hi'>('en');
  const [seconds, setSeconds] = useState(0);
  const [isHumanEscalated, setIsHumanEscalated] = useState(false);
  const [transcriptLines, setTranscriptLines] = useState<
    { speaker: 'agent' | 'prospect' | 'system'; text: string; timestamp: string; isObjection?: boolean }[]
  >([]);

  const currentStep = DEMO_SIMULATED_CALL_STEPS[stepIndex];

  // Timer effect
  useEffect(() => {
    let timer: any;
    if (isPlaying && stepIndex < DEMO_SIMULATED_CALL_STEPS.length - 1) {
      timer = setInterval(() => {
        setSeconds((prev) => prev + 1);
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [isPlaying, stepIndex]);

  // Step advancement simulation effect
  useEffect(() => {
    let stepTimer: any;
    if (isPlaying && stepIndex < DEMO_SIMULATED_CALL_STEPS.length - 1) {
      stepTimer = setTimeout(() => {
        const nextIdx = stepIndex + 1;
        setStepIndex(nextIdx);

        // Add transcript entry
        const step = DEMO_SIMULATED_CALL_STEPS[nextIdx];
        if (step.agentSpeech) {
          setTranscriptLines((prev) => [
            ...prev,
            {
              speaker: 'agent',
              text: step.agentSpeech,
              timestamp: formatTime(seconds + 2)
            }
          ]);
        }
        if (step.prospectSpeech) {
          setTranscriptLines((prev) => [
            ...prev,
            {
              speaker: 'prospect',
              text: step.prospectSpeech,
              timestamp: formatTime(seconds + 5),
              isObjection: step.status === 'objection'
            }
          ]);
        }

        if (nextIdx === DEMO_SIMULATED_CALL_STEPS.length - 1) {
          setIsPlaying(false);
        }
      }, 6000);
    }
    return () => clearTimeout(stepTimer);
  }, [isPlaying, stepIndex, seconds]);

  const handleStartCall = () => {
    setIsPlaying(true);
    setStepIndex(1);
    setSeconds(5);
    setTranscriptLines([
      {
        speaker: 'agent',
        text: DEMO_SIMULATED_CALL_STEPS[1].agentSpeech,
        timestamp: '00:05'
      },
      {
        speaker: 'prospect',
        text: DEMO_SIMULATED_CALL_STEPS[1].prospectSpeech,
        timestamp: '00:12'
      }
    ]);
  };

  const handleEscalateToHuman = () => {
    setIsHumanEscalated(true);
    setIsPlaying(false);
    setStepIndex(4); // human_handoff state
  };

  const handleFinishAndNavigate = async () => {
    const finishedRecord: CallRecord = {
      call_id: `call_${Date.now()}`,
      lead_id: lead.id,
      prospect_name: lead.name,
      company_name: lead.company.name,
      status: 'completed',
      agent_name: 'Maya',
      language: language,
      duration_seconds: seconds || 134,
      outcome: 'Qualified - follow-up requested',
      sentiment: 'Positive',
      created_at: new Date().toISOString(),
      qualification: {
        need: 'SharePoint Online implementation & legacy migration',
        timeline: '4–6 weeks',
        budget: 'Under Q4 internal review',
        decisionProcess: 'Technical consultation followed by executive sign-off'
      },
      summary: `Confirmed requirement for ${lead.company.name}. Prospect agreed to Thursday technical discovery meeting.`,
      next_best_action: 'Schedule a 30-minute technical discovery meeting within two business days.',
      next_best_action_reasoning: 'Elena Carter confirmed explicit budget and timeline. Technical consultation request accepted.',
      follow_up_required: true,
      transcript: language === 'hi' ? HINDI_DEMO_TRANSCRIPT : transcriptLines
    };

    await apiAdapter.addCallRecord(finishedRecord);
    if (onCallCompleted) onCallCompleted(finishedRecord);
    navigate(`/calls/${finishedRecord.call_id}`);
  };

  const formatTime = (totalSecs: number) => {
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Top Controller Header */}
      <Card padding="md" className="space-y-4">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 border-b border-border-hairline pb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-brand-tint text-brand flex items-center justify-center font-bold text-sm">
              M
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-semibold text-text-primary">
                  AI Voice Agent (Maya)
                </h3>
                <Badge variant="brand" size="sm">
                  Consultative Tone
                </Badge>
              </div>
              <p className="text-xs text-text-secondary mt-0.5">
                Calling <strong className="text-text-primary">{lead.name}</strong> ({lead.company.name})
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Language Selector */}
            <div className="flex items-center gap-1 bg-canvas border border-border-hairline p-1 rounded-ctrl text-xs">
              <Languages className="w-3.5 h-3.5 text-text-muted ml-1" />
              <button
                onClick={() => setLanguage('en')}
                className={`px-2 py-0.5 rounded-ctrl text-[11px] font-medium transition-colors ${
                  language === 'en' ? 'bg-surface text-brand font-semibold shadow-xs' : 'text-text-secondary'
                }`}
              >
                English
              </button>
              <button
                onClick={() => setLanguage('hi')}
                className={`px-2 py-0.5 rounded-ctrl text-[11px] font-medium transition-colors ${
                  language === 'hi' ? 'bg-surface text-brand font-semibold shadow-xs' : 'text-text-secondary'
                }`}
              >
                Hindi (POC)
              </button>
            </div>

            {/* Timer */}
            <div className="flex items-center gap-1.5 px-3 py-1 bg-canvas border border-border-hairline rounded-ctrl num-mono text-sm font-semibold text-text-primary">
              <Clock className="w-3.5 h-3.5 text-brand" />
              <span>{formatTime(seconds)}</span>
            </div>
          </div>
        </div>

        {/* State Machine Waveform Indicator (Signature Motion) */}
        <div className="p-4 bg-canvas border border-border-hairline rounded-card flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            {/* Waveform Animation */}
            <div className="flex items-center gap-1 h-6">
              {[40, 70, 100, 60, 90, 50, 80].map((h, i) => (
                <span
                  key={i}
                  className={`w-1 bg-brand rounded-full transition-all duration-300 ${
                    isPlaying ? 'animate-pulse' : 'opacity-40'
                  }`}
                  style={{ height: isPlaying ? `${h}%` : '30%' }}
                />
              ))}
            </div>

            <div>
              <span className="text-xs font-semibold text-text-primary block">
                {currentStep.label}
              </span>
              <span className="text-[11px] text-text-muted">
                Deterministic voice state machine
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {!isPlaying && stepIndex === 0 && (
              <Button
                variant="brand"
                size="md"
                onClick={handleStartCall}
                leftIcon={<PhoneCall className="w-4 h-4" />}
              >
                Launch Voice Qualification
              </Button>
            )}

            {isPlaying && (
              <Button
                variant="outline"
                size="sm"
                onClick={handleEscalateToHuman}
                leftIcon={<UserCheck className="w-3.5 h-3.5 text-warning" />}
                className="text-xs border-warning/40 text-text-primary hover:bg-warning-tint"
              >
                Escalate to Human Control
              </Button>
            )}

            {(stepIndex > 0 || isHumanEscalated) && (
              <Button
                variant="evidence"
                size="md"
                onClick={handleFinishAndNavigate}
                rightIcon={<CheckCircle2 className="w-4 h-4" />}
              >
                View Call Outcome & Summary
              </Button>
            )}
          </div>
        </div>
      </Card>

      {/* Human Handoff Context Card (Triggered during objection or escalation) */}
      {(stepIndex === 4 || currentStep.status === 'objection' || isHumanEscalated) && (
        <div className="p-4 bg-warning-tint border border-warning/30 rounded-card space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-warning shrink-0" />
              <h4 className="text-xs font-semibold text-text-primary">
                Human-in-the-Loop Handoff Triggered
              </h4>
            </div>
            <Badge variant="warning" size="sm">
              Context Carried Over
            </Badge>
          </div>

          <p className="text-xs text-text-secondary leading-relaxed">
            The prospect raised an objection regarding legacy data cleanup risk. Full lead profile, evidence snippets, and preceding conversation transcript have been synced to the human operator control panel.
          </p>

          <div className="p-3 bg-surface border border-border-hairline rounded-ctrl text-xs space-y-1">
            <div className="font-semibold text-text-primary">Carried Context Payload:</div>
            <div className="text-text-secondary">
              • Prospect: {lead.name} ({lead.title}) · Company: {lead.company.name}
            </div>
            <div className="text-text-secondary">
              • Validated Need: SharePoint Online implementation & legacy migration (4-6 week urgency)
            </div>
            <div className="text-text-secondary">
              • Preceding Objection: Vendor overpromise history on data audit before cutover
            </div>
          </div>
        </div>
      )}

      {/* Live Transcript Stream */}
      <Card padding="md" className="space-y-4">
        <div className="flex items-center justify-between border-b border-border-hairline pb-3">
          <h4 className="text-xs font-semibold text-text-primary flex items-center gap-2">
            <Volume2 className="w-4 h-4 text-brand" />
            Live Voice Transcript Stream
          </h4>
          <span className="num-mono text-[11px] text-text-muted">
            {transcriptLines.length} utterances recorded
          </span>
        </div>

        <div className="space-y-3 max-h-[360px] overflow-y-auto pr-1">
          {transcriptLines.length === 0 ? (
            <div className="p-8 text-center text-text-muted text-xs">
              Click "Launch Voice Qualification" above to simulate the deterministic voice conversation.
            </div>
          ) : (
            transcriptLines.map((line, i) => (
              <div
                key={i}
                className={`p-3 rounded-card text-xs space-y-1 border ${
                  line.speaker === 'agent'
                    ? 'bg-brand-tint/40 border-brand/20 ml-0 mr-8'
                    : line.isObjection
                    ? 'bg-warning-tint/60 border-warning/30 ml-8 mr-0'
                    : 'bg-canvas border-border-hairline ml-8 mr-0'
                }`}
              >
                <div className="flex items-center justify-between text-[11px]">
                  <span className="font-semibold text-text-primary">
                    {line.speaker === 'agent' ? 'Maya (AI Sales Agent)' : lead.name}
                  </span>
                  <span className="num-mono text-text-muted">{line.timestamp}</span>
                </div>
                <p className="text-text-secondary leading-relaxed">{line.text}</p>
                {line.isObjection && (
                  <span className="inline-block mt-1 text-[10px] font-medium text-warning bg-warning-tint px-1.5 py-0.5 rounded-ctrl border border-warning/20">
                    Objection Detected: Vendor Risk Concern
                  </span>
                )}
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
};
