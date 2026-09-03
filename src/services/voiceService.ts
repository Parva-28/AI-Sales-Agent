/**
 * Voice Service — HTTP client for the real-time AI voice qualification pipeline.
 * Mirrors aiService.ts's shape and demo-mode/availability conventions.
 */

import { AI_API_BASE_URL, DEMO_MODE } from '../config/constants';

export interface VoiceLeadContext {
  prospectName: string;
  companyName: string;
  jobTitle?: string;
  requirementText?: string;
  qualifyingQuestions?: string[];
}

export interface VoiceTurnResult {
  prospectTranscript?: string;
  agentReplyText: string;
  agentAudioBase64: string;
  isObjection: boolean;
  callShouldEnd: boolean;
}

export interface VoiceStatus {
  configured: boolean;
  missing: string[];
}

function toApiLeadContext(ctx: VoiceLeadContext) {
  return {
    prospect_name: ctx.prospectName,
    company_name: ctx.companyName,
    job_title: ctx.jobTitle || '',
    requirement_text: ctx.requirementText || '',
    qualifying_questions: ctx.qualifyingQuestions || [],
  };
}

function fromApiTurn(data: any): VoiceTurnResult {
  return {
    prospectTranscript: data.prospect_transcript,
    agentReplyText: data.agent_reply_text,
    agentAudioBase64: data.agent_audio_base64 || '',
    isObjection: !!data.is_objection,
    callShouldEnd: !!data.call_should_end,
  };
}

class VoiceService {
  private baseUrl = AI_API_BASE_URL;

  /** Check whether the real voice pipeline (backend + Sarvam + an LLM provider) is ready. */
  async getStatus(): Promise<VoiceStatus> {
    if (DEMO_MODE) return { configured: false, missing: ['Demo mode is enabled'] };
    try {
      const res = await fetch(`${this.baseUrl}/voice/status`, { signal: AbortSignal.timeout(4000) });
      if (!res.ok) return { configured: false, missing: ['Voice backend unreachable'] };
      return await res.json();
    } catch {
      return { configured: false, missing: ['Voice backend unreachable'] };
    }
  }

  /** Generate the AI agent's opening line for a new call. */
  async startCall(leadContext: VoiceLeadContext, language: 'en' | 'hi'): Promise<VoiceTurnResult> {
    const res = await fetch(`${this.baseUrl}/voice/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lead_context: toApiLeadContext(leadContext), language }),
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || `Voice call start failed: ${res.status}`);
    }
    return fromApiTurn(await res.json());
  }

  /** Send one recorded prospect turn (mic audio) and get the agent's spoken reply back. */
  async sendTurn(
    audioBlob: Blob,
    history: { speaker: 'agent' | 'prospect'; text: string }[],
    leadContext: VoiceLeadContext,
    language: 'en' | 'hi'
  ): Promise<VoiceTurnResult> {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'turn.webm');
    formData.append('lead_context', JSON.stringify(toApiLeadContext(leadContext)));
    formData.append('conversation_history', JSON.stringify(history));
    formData.append('language', language);

    const res = await fetch(`${this.baseUrl}/voice/chat`, { method: 'POST', body: formData });
    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || `Voice turn failed: ${res.status}`);
    }
    return fromApiTurn(await res.json());
  }
}

export const voiceService = new VoiceService();
