import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../ui/Card';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import type { Lead, CallRecord } from '../../types';
import { DEMO_SIMULATED_CALL_STEPS, HINDI_DEMO_TRANSCRIPT } from '../../mocks/mockCalls';
import { apiAdapter } from '../../services/apiAdapter';
import { voiceService, type VoiceLeadContext } from '../../services/voiceService';
import {
  PhoneCall,
  UserCheck,
  Volume2,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Languages,
  Mic,
  Square,
  Loader2,
  MicOff
} from 'lucide-react';

export interface VoiceCallSimulatorProps {
  lead: Lead;
  qualifyingQuestions?: string[];
  initialLanguage?: 'en' | 'hi';
  onCallCompleted?: (call: CallRecord) => void;
}

type TranscriptLine = { speaker: 'agent' | 'prospect' | 'system'; text: string; timestamp: string; isObjection?: boolean };
type EngineMode = 'checking' | 'live' | 'simulated';

function leadToVoiceContext(lead: Lead, qualifyingQuestions?: string[]): VoiceLeadContext {
  return {
    prospectName: lead.name,
    companyName: lead.company.name,
    jobTitle: lead.title,
    requirementText: lead.requirementText,
    qualifyingQuestions:
      qualifyingQuestions && qualifyingQuestions.length > 0
        ? qualifyingQuestions
        : [
            'What is your target timeline for this project?',
            'Do you have budget allocated for this initiative?',
            'Are you the primary decision maker, or is anyone else involved?'
          ]
  };
}

export const VoiceCallSimulator: React.FC<VoiceCallSimulatorProps> = ({
  lead,
  qualifyingQuestions,
  initialLanguage,
  onCallCompleted
}) => {
  const navigate = useNavigate();

  // Shared state (both engines)
  const [engineMode, setEngineMode] = useState<EngineMode>('checking');
  const [stepIndex, setStepIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [language, setLanguage] = useState<'en' | 'hi'>(initialLanguage || 'en');
  const [seconds, setSeconds] = useState(0);
  const [isHumanEscalated, setIsHumanEscalated] = useState(false);
  const [transcriptLines, setTranscriptLines] = useState<TranscriptLine[]>([]);

  // Live-engine-only state
  const [isConnectingLive, setIsConnectingLive] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isProcessingTurn, setIsProcessingTurn] = useState(false);
  const [liveObjectionFlagged, setLiveObjectionFlagged] = useState(false);
  const [liveCallReadyToEnd, setLiveCallReadyToEnd] = useState(false);
  const [liveError, setLiveError] = useState<string | null>(null);
  const [micError, setMicError] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const currentAudioRef = useRef<HTMLAudioElement | null>(null);

  const currentStep = DEMO_SIMULATED_CALL_STEPS[stepIndex];

  /** Play synthesized speech, stopping any turn's audio still playing so replies never overlap. */
  const playAudio = (base64: string): Promise<void> => {
    return new Promise((resolve) => {
      currentAudioRef.current?.pause();
      if (!base64) {
        resolve();
        return;
      }
      const audio = new Audio(`data:audio/wav;base64,${base64}`);
      currentAudioRef.current = audio;
      const finish = () => {
        if (currentAudioRef.current === audio) setIsSpeaking(false);
        resolve();
      };
      audio.onplaying = () => setIsSpeaking(true);
      audio.onended = finish;
      audio.onerror = finish;
      audio.onpause = finish;
      audio.play().catch(finish);
    });
  };

  // Determine which engine to use, once, on mount
  useEffect(() => {
    voiceService.getStatus().then((status) => {
      setEngineMode(status.configured ? 'live' : 'simulated');
    });
  }, []);

  // Call timer — shared by both engines
  useEffect(() => {
    let timer: any;
    if (isPlaying && (engineMode === 'live' ? !liveCallReadyToEnd || isRecording || isProcessingTurn : stepIndex < DEMO_SIMULATED_CALL_STEPS.length - 1)) {
      timer = setInterval(() => {
        setSeconds((prev) => prev + 1);
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [isPlaying, stepIndex, engineMode, liveCallReadyToEnd, isRecording, isProcessingTurn]);

  // Scripted step advancement — simulated engine only
  useEffect(() => {
    let stepTimer: any;
    if (engineMode === 'simulated' && isPlaying && stepIndex < DEMO_SIMULATED_CALL_STEPS.length - 1) {
      stepTimer = setTimeout(() => {
        const nextIdx = stepIndex + 1;
        setStepIndex(nextIdx);

        const step = DEMO_SIMULATED_CALL_STEPS[nextIdx];
        if (step.agentSpeech) {
          setTranscriptLines((prev) => [
            ...prev,
            { speaker: 'agent', text: step.agentSpeech, timestamp: formatTime(seconds + 2) }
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
    // `seconds` is deliberately excluded — it ticks every 1s and is only read
    // here (via closure, for the new lines' timestamps) at the moment the
    // 6s timeout actually fires. Including it would cancel and restart this
    // timer every second, so the step would never advance.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [engineMode, isPlaying, stepIndex]);

  // Release the mic and stop any playing audio on unmount
  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((t) => t.stop());
      currentAudioRef.current?.pause();
    };
  }, []);

  const handleStartCallSimulated = () => {
    setIsPlaying(true);
    setStepIndex(1);
    setSeconds(5);
    setTranscriptLines([
      { speaker: 'agent', text: DEMO_SIMULATED_CALL_STEPS[1].agentSpeech, timestamp: '00:05' },
      { speaker: 'prospect', text: DEMO_SIMULATED_CALL_STEPS[1].prospectSpeech, timestamp: '00:12' }
    ]);
  };

  const handleStartCallLive = async () => {
    setIsConnectingLive(true);
    setLiveError(null);
    try {
      const result = await voiceService.startCall(leadToVoiceContext(lead, qualifyingQuestions), language);
      // The call is live the moment we have a greeting to show — don't keep
      // showing "Connecting…" for the several seconds it takes the greeting
      // audio to finish playing back.
      setIsPlaying(true);
      setIsConnectingLive(false);
      setSeconds(0);
      setTranscriptLines([{ speaker: 'agent', text: result.agentReplyText, timestamp: '00:00' }]);
      if (result.isObjection) setLiveObjectionFlagged(true);
      if (result.callShouldEnd) setLiveCallReadyToEnd(true);
      await playAudio(result.agentAudioBase64);
    } catch (err: any) {
      setLiveError(err.message || 'Could not start the call.');
      setIsConnectingLive(false);
    }
  };

  const handleStartRecording = async () => {
    setMicError(null);
    setLiveError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus') ? 'audio/webm;codecs=opus' : 'audio/webm';
      const recorder = new MediaRecorder(stream, { mimeType });
      audioChunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data);
      };
      recorder.start();
      mediaRecorderRef.current = recorder;
      setIsRecording(true);
    } catch {
      setMicError('Microphone access was denied or is unavailable in this browser.');
    }
  };

  const handleStopRecordingAndSend = async () => {
    const recorder = mediaRecorderRef.current;
    if (!recorder) return;
    setIsRecording(false);
    setIsProcessingTurn(true);
    setLiveError(null);

    try {
      const blob: Blob = await new Promise((resolve) => {
        recorder.onstop = () => resolve(new Blob(audioChunksRef.current, { type: recorder.mimeType }));
        recorder.stop();
      });
      streamRef.current?.getTracks().forEach((t) => t.stop());

      const history = transcriptLines
        .filter((l) => l.speaker !== 'system')
        .map((l) => ({ speaker: l.speaker as 'agent' | 'prospect', text: l.text }));

      const result = await voiceService.sendTurn(blob, history, leadToVoiceContext(lead, qualifyingQuestions), language);
      const ts = formatTime(seconds);

      setTranscriptLines((prev) => [
        ...prev,
        ...(result.prospectTranscript
          ? [{ speaker: 'prospect' as const, text: result.prospectTranscript, timestamp: ts, isObjection: result.isObjection }]
          : []),
        { speaker: 'agent' as const, text: result.agentReplyText, timestamp: formatTime(seconds + 1) }
      ]);

      if (result.isObjection) setLiveObjectionFlagged(true);
      if (result.callShouldEnd) setLiveCallReadyToEnd(true);

      await playAudio(result.agentAudioBase64);
    } catch (err: any) {
      setLiveError(err.message || 'That turn failed — you can try recording again.');
    } finally {
      setIsProcessingTurn(false);
    }
  };

  const handleContinueInSimulatedMode = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    setMicError(null);
    setLiveError(null);
    setIsRecording(false);
    setIsProcessingTurn(false);
    setIsPlaying(false);
    setEngineMode('simulated');
  };

  const handleEscalateToHuman = () => {
    setIsHumanEscalated(true);
    setIsPlaying(false);
    if (engineMode === 'simulated') setStepIndex(4);
    streamRef.current?.getTracks().forEach((t) => t.stop());
    setIsRecording(false);
  };

  const handleFinishAndNavigate = async () => {
    const isLive = engineMode === 'live' && transcriptLines.some((l) => l.speaker !== 'system');
    const hadObjection = isLive ? liveObjectionFlagged : transcriptLines.some((l) => l.isObjection);

    const finishedRecord: CallRecord = {
      call_id: `call_${Date.now()}`,
      lead_id: lead.id,
      prospect_name: lead.name,
      company_name: lead.company.name,
      status: 'completed',
      agent_name: 'Maya',
      language,
      duration_seconds: seconds || 134,
      outcome: isLive
        ? liveCallReadyToEnd
          ? 'Qualified — live AI call completed'
          : 'Live AI call ended by operator'
        : 'Qualified - follow-up requested',
      sentiment: hadObjection ? 'Neutral' : 'Positive',
      created_at: new Date().toISOString(),
      qualification: isLive
        ? {
            need: lead.requirementText,
            timeline: 'Discussed live — see transcript for specifics',
            budget: 'Discussed live — see transcript for specifics',
            decisionProcess: 'Discussed live — see transcript for specifics'
          }
        : {
            need: 'SharePoint Online implementation & legacy migration',
            timeline: '4–6 weeks',
            budget: 'Under Q4 internal review',
            decisionProcess: 'Technical consultation followed by executive sign-off'
          },
      summary: isLive
        ? `Live AI qualification call with ${lead.name} at ${lead.company.name} — ${transcriptLines.filter((l) => l.speaker !== 'system').length} exchanges recorded. Review the transcript below for specifics.`
        : `Confirmed requirement for ${lead.company.name}. Prospect agreed to Thursday technical discovery meeting.`,
      next_best_action: isLive
        ? 'Review the live call transcript and confirm next steps with the prospect.'
        : 'Schedule a 30-minute technical discovery meeting within two business days.',
      next_best_action_reasoning: isLive
        ? 'Generated from a real-time AI voice conversation — confirm specific commitments against the transcript before follow-up.'
        : 'Elena Carter confirmed explicit budget and timeline. Technical consultation request accepted.',
      follow_up_required: true,
      transcript: isLive ? transcriptLines : language === 'hi' ? HINDI_DEMO_TRANSCRIPT : transcriptLines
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

  const showHandoffCard =
    isHumanEscalated ||
    (engineMode === 'live' ? liveObjectionFlagged : stepIndex === 4 || currentStep.status === 'objection');

  const stateLabel =
    engineMode === 'live'
      ? isConnectingLive
        ? 'Connecting…'
        : isSpeaking
        ? 'Speaking - Maya'
        : isProcessingTurn
        ? 'Maya is thinking…'
        : isRecording
        ? 'Listening…'
        : isPlaying
        ? liveCallReadyToEnd
          ? 'Ready to wrap up'
          : 'Call active — your turn'
        : 'Ready to call'
      : engineMode === 'checking' ? 'Checking voice availability...' : currentStep.label;

  const callHasStarted = isPlaying || transcriptLines.some((l) => l.speaker !== 'system');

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
              <div className="flex items-center gap-2 flex-wrap">
                <h3 className="text-sm font-semibold text-text-primary">
                  AI Voice Agent (Maya)
                </h3>
                <Badge variant="brand" size="sm">
                  Consultative Tone
                </Badge>
                {engineMode === 'live' && (
                  <Badge variant="success" size="sm" icon={<Mic className="w-3 h-3" />}>
                    Live Voice AI
                  </Badge>
                )}
                {engineMode === 'simulated' && (
                  <Badge variant="muted" size="sm">
                    Simulated Demo Mode
                  </Badge>
                )}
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
                disabled={callHasStarted}
                className={`px-2 py-0.5 rounded-ctrl text-[11px] font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                  language === 'en' ? 'bg-surface text-brand font-semibold shadow-xs' : 'text-text-secondary'
                }`}
              >
                English
              </button>
              <button
                onClick={() => setLanguage('hi')}
                disabled={callHasStarted}
                className={`px-2 py-0.5 rounded-ctrl text-[11px] font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                  language === 'hi' ? 'bg-surface text-brand font-semibold shadow-xs' : 'text-text-secondary'
                }`}
              >
                {engineMode === 'live' ? 'Hindi' : 'Hindi (POC)'}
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
                    isPlaying || isRecording || isProcessingTurn ? 'animate-pulse' : 'opacity-40'
                  }`}
                  style={{ height: isPlaying || isRecording || isProcessingTurn ? `${h}%` : '30%' }}
                />
              ))}
            </div>

            <div>
              <span role="status" aria-live="polite" className="text-lg font-semibold text-text-primary block">
                {stateLabel}
              </span>
              <span className="text-[11px] text-text-muted">
                {engineMode === 'live' ? 'Live conversation - microphone and speaker' : engineMode === 'checking' ? 'Checking voice engine status…' : 'Demo - scripted qualification walkthrough'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-wrap justify-end">
            {/* SIMULATED ENGINE controls */}
            {engineMode === 'simulated' && !isPlaying && stepIndex === 0 && (
              <Button
                variant="brand"
                size="md"
                onClick={handleStartCallSimulated}
                leftIcon={<PhoneCall className="w-4 h-4" />}
              >
                Launch Voice Qualification
              </Button>
            )}

            {/* LIVE ENGINE controls */}
            {engineMode === 'live' && !callHasStarted && (
              <Button
                variant="brand"
                size="md"
                onClick={handleStartCallLive}
                isLoading={isConnectingLive}
                leftIcon={<PhoneCall className="w-4 h-4" />}
              >
                Start Live Qualification Call
              </Button>
            )}

            {engineMode === 'live' && callHasStarted && !isHumanEscalated && (
              <>
                {!isRecording && !isProcessingTurn && !isSpeaking && (
                  <Button
                    variant="evidence"
                    size="md"
                    onClick={handleStartRecording}
                    leftIcon={<Mic className="w-4 h-4" />}
                  >
                    Record Your Reply
                  </Button>
                )}
                {isRecording && (
                  <Button
                    variant="danger"
                    size="md"
                    onClick={handleStopRecordingAndSend}
                    leftIcon={<Square className="w-4 h-4" />}
                    className="animate-pulse"
                  >
                    Stop &amp; Send
                  </Button>
                )}
                {isProcessingTurn && (
                  <Button variant="outline" size="md" disabled isLoading leftIcon={<Loader2 className="w-4 h-4" />}>
                    Processing…
                  </Button>
                )}
              </>
            )}

            {/* Shared: escalate + finish */}
            {isPlaying && !isHumanEscalated && (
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

            {(engineMode === 'simulated' ? stepIndex > 0 : callHasStarted) && !isRecording && !isProcessingTurn && !isConnectingLive && (
              <Button
                variant="evidence"
                size="md"
                onClick={handleFinishAndNavigate}
                rightIcon={<CheckCircle2 className="w-4 h-4" />}
              >
                View Call Outcome &amp; Summary
              </Button>
            )}
          </div>
        </div>

        {/* Mic Permission Error */}
        {micError && (
          <div className="p-3 bg-danger-tint border border-danger/25 rounded-card flex items-center justify-between gap-3 text-xs">
            <span className="flex items-center gap-2 text-text-secondary">
              <MicOff className="w-4 h-4 text-danger shrink-0" />
              {micError}
            </span>
            <Button variant="outline" size="sm" onClick={handleContinueInSimulatedMode} className="text-xs shrink-0">
              Continue in Simulated Mode
            </Button>
          </div>
        )}

        {/* Live Turn/Call Error */}
        {liveError && !micError && (
          <div className="p-3 bg-danger-tint border border-danger/25 rounded-card text-xs text-text-secondary">
            <span className="text-danger font-semibold">Voice Error:</span> {liveError}
          </div>
        )}
      </Card>

      {/* Human Handoff Context Card (Triggered during objection or escalation) */}
      {showHandoffCard && (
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
            {engineMode === 'live'
              ? 'The prospect raised a concern during the live call. Full lead profile, evidence snippets, and the preceding conversation transcript have been synced to the human operator control panel.'
              : 'The prospect raised an objection regarding legacy data cleanup risk. Full lead profile, evidence snippets, and preceding conversation transcript have been synced to the human operator control panel.'}
          </p>

          <div className="p-3 bg-surface border border-border-hairline rounded-ctrl text-xs space-y-1">
            <div className="font-semibold text-text-primary">Carried Context Payload:</div>
            <div className="text-text-secondary">
              • Prospect: {lead.name} ({lead.title}) · Company: {lead.company.name}
            </div>
            <div className="text-text-secondary">
              • Requirement: {lead.requirementText.slice(0, 140)}{lead.requirementText.length > 140 ? '…' : ''}
            </div>
            {engineMode !== 'live' && (
              <div className="text-text-secondary">
                • Preceding Objection: Vendor overpromise history on data audit before cutover
              </div>
            )}
          </div>
        </div>
      )}

      {/* Live Transcript Stream */}
      <Card padding="md" className="space-y-4">
        <div className="flex items-center justify-between border-b border-border-hairline pb-3">
          <h4 className="text-xs font-semibold text-text-primary flex items-center gap-2">
            <Volume2 className="w-4 h-4 text-brand" />
            {engineMode === 'live' ? 'Live conversation transcript' : 'Demo conversation transcript'}
          </h4>
          <span className="num-mono text-[11px] text-text-muted">
            {transcriptLines.length} utterances recorded
          </span>
        </div>

        <div className="space-y-3 max-h-[360px] overflow-y-auto pr-1">
          {transcriptLines.length === 0 ? (
            <div className="p-8 text-center text-text-muted text-xs">
              {engineMode === 'live'
                ? 'Click "Start Live Qualification Call" above to begin a real AI voice conversation.'
                : 'Click "Launch Voice Qualification" above to simulate the deterministic voice conversation.'}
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
                <p className="demo-caption text-sm text-text-primary leading-relaxed">{line.text}</p>
                {line.isObjection && (
                  <span className="inline-block mt-1 text-[10px] font-medium text-warning bg-warning-tint px-1.5 py-0.5 rounded-ctrl border border-warning/20">
                    Objection Detected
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
