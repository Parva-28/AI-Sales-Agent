import React, { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { clsx } from 'clsx';
import { Headphones, Mic, PhoneOff, Send, Square } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input, Label, Select } from '../../components/ui/Field';
import { ErrorBanner, InfoBanner, PageHeader, StatusBadge } from '../../components/ui/Common';
import { AgentAvatar } from '../../components/ui/AgentAvatar';
import { CallWaveform } from '../../components/ui/CallWaveform';
import { LanguageSelect, useLanguageName, useLanguages } from '../../components/shared/LanguageSelect';
import { BlockedClaims } from '../../components/shared/BlockedClaims';
import { api, errorText } from '../../lib/api';
import { AudioLevelMeter } from '../../lib/audioLevel';
import type { Call, LanguageEvent, Lead, Paginated } from '../../lib/types';
import { useI18n } from '../../lib/i18n';

interface TurnResponse {
  reply: string;
  audio: string;
  intent: string;
  ended: boolean;
  prospectText?: string;
  /** The language this reply is written in, and so must be spoken in. */
  language?: string;
  /** The language the agent is now listening and speaking in. */
  activeLanguage?: string;
  languageChange?: LanguageEvent | null;
  /** Sentences the claim guard dropped from this reply before it was spoken. */
  blocked?: string[];
}

const BCP47: Record<string, string> = {
  en: 'en-US', 'en-IN': 'en-IN', 'en-GB': 'en-GB', hi: 'hi-IN', bn: 'bn-IN', ta: 'ta-IN', te: 'te-IN', kn: 'kn-IN',
  ml: 'ml-IN', mr: 'mr-IN', gu: 'gu-IN', pa: 'pa-IN', es: 'es-ES', fr: 'fr-FR', de: 'de-DE', pt: 'pt-BR', ar: 'ar-AE'
};

// Minimal typing for the browser Web Speech API (not in the default DOM lib).
interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  onresult: ((e: { results: { [i: number]: { [j: number]: { transcript: string } } } }) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}
type SpeechCtor = new () => SpeechRecognitionLike;
const SpeechRecognitionImpl: SpeechCtor | undefined =
  (window as unknown as { SpeechRecognition?: SpeechCtor; webkitSpeechRecognition?: SpeechCtor }).SpeechRecognition ||
  (window as unknown as { webkitSpeechRecognition?: SpeechCtor }).webkitSpeechRecognition;

export const TestCallPage: React.FC = () => {
  const { t } = useI18n();
  const [params] = useSearchParams();
  const languages = useLanguages();
  const [leads, setLeads] = useState<Lead[]>([]);
  const [leadId, setLeadId] = useState(params.get('leadId') || '');
  const languageName = useLanguageName();
  const [language, setLanguage] = useState('en');
  // Where the call started is `language`; the prospect can move it from there.
  const [activeLanguage, setActiveLanguage] = useState('en');
  const [serverStt, setServerStt] = useState(false);
  const [callId, setCallId] = useState<string | null>(null);
  const [lines, setLines] = useState<{ speaker: 'agent' | 'prospect' | 'switch'; text: string; blocked?: string[] }[]>([]);
  // Only the newest request's reply is shown and played; an older one arriving late is dropped.
  const turnSeq = useRef(0);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [ended, setEnded] = useState(false);
  const [result, setResult] = useState<Call | null>(null);
  const [error, setError] = useState<string | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const recognition = useRef<SpeechRecognitionLike | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const meter = useRef(new AudioLevelMeter());
  // Stable identity: the waveform polls this every frame, so it must not change.
  const getLevel = useRef(() => meter.current.level()).current;

  useEffect(() => {
    api.get<Paginated<Lead>>('/leads', { pageSize: 100, sort: 'fit' }).then((r) => {
      setLeads(r.items);
      const lead = r.items.find((l) => l.id === leadId);
      if (lead?.preferredLanguage) setLanguage(lead.preferredLanguage);
    });
    api.get<{ speechToText: boolean }>('/voice/status').then((s) => setServerStt(s.speechToText)).catch(() => undefined);
    const m = meter.current;
    return () => {
      audioRef.current?.pause();
      window.speechSynthesis?.cancel();
      m.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    // Braces matter: an effect must return a cleanup function or nothing, and smooth
    // scrollIntoView resolves to a Promise in some browsers.
    bottom.current?.scrollIntoView({ behavior: 'smooth' });
  }, [lines]);

  const current = callId ? activeLanguage : language;
  const naturalVoice = languages.find((l) => l.code === current)?.naturalVoice ?? false;
  const useServerMic = serverStt && naturalVoice;
  const micAvailable = useServerMic || !!SpeechRecognitionImpl;

  const speak = (reply: string, audio: string, lang: string) => {
    audioRef.current?.pause();
    window.speechSynthesis?.cancel();
    if (audio) {
      audioRef.current = new Audio(`data:audio/wav;base64,${audio}`);
      meter.current.attachElement(audioRef.current);
      audioRef.current.play().catch(() => undefined);
    } else if (window.speechSynthesis) {
      const u = new SpeechSynthesisUtterance(reply);
      u.lang = BCP47[lang] || 'en-US';
      window.speechSynthesis.speak(u);
    }
  };

  const handleTurn = (res: TurnResponse) => {
    const change = res.languageChange;
    setLines((l) => [
      ...l,
      ...(res.prospectText ? [{ speaker: 'prospect' as const, text: res.prospectText }] : []),
      ...(change ? [{ speaker: 'switch' as const, text: `${t('Switched to {language}', { language: languageName(change.to) })} · ${change.reason === 'explicit' ? t('you asked') : t('heard in your speech')}` }] : []),
      { speaker: 'agent', text: res.reply, blocked: res.blocked }
    ]);
    if (res.activeLanguage) setActiveLanguage(res.activeLanguage);
    speak(res.reply, res.audio, res.language || res.activeLanguage || current);
    if (res.ended) setEnded(true);
  };

  const start = async () => {
    // Browsers start audio contexts suspended; this click is the gesture that frees it.
    meter.current.resume();
    setError(null);
    setBusy(true);
    setLines([]);
    setEnded(false);
    setResult(null);
    setActiveLanguage(language);
    turnSeq.current += 1;
    try {
      const res = await api.post<TurnResponse & { call: Call }>('/voice/sessions', { leadId, language });
      setCallId(res.call.id);
      handleTurn(res);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const send = async (payload: { text?: string; audio?: Blob }) => {
    if (!callId) return;
    const seq = ++turnSeq.current;
    setBusy(true);
    setError(null);
    try {
      const fd = new FormData();
      if (payload.text) fd.append('text', payload.text);
      if (payload.audio) fd.append('audio', payload.audio, 'turn.webm');
      const res = await api.post<TurnResponse>(`/voice/sessions/${callId}/turn`, fd);
      if (seq !== turnSeq.current) return; // superseded, or the call was ended meanwhile
      handleTurn(res);
      setText('');
    } catch (e) {
      if (seq === turnSeq.current) setError(errorText(e));
    } finally {
      if (seq === turnSeq.current) setBusy(false);
    }
  };

  const toggleMic = async () => {
    if (recording) {
      if (useServerMic) recorder.current?.stop();
      else recognition.current?.stop();
      return;
    }
    audioRef.current?.pause();
    window.speechSynthesis?.cancel();
    if (useServerMic) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        meter.current.attachStream(stream);
        const rec = new MediaRecorder(stream);
        chunks.current = [];
        rec.ondataavailable = (e) => e.data.size && chunks.current.push(e.data);
        rec.onstop = () => {
          stream.getTracks().forEach((t) => t.stop());
          setRecording(false);
          send({ audio: new Blob(chunks.current, { type: rec.mimeType || 'audio/webm' }) });
        };
        rec.start();
        recorder.current = rec;
        setRecording(true);
      } catch {
        setError(t('Microphone access was denied.'));
      }
    } else if (SpeechRecognitionImpl) {
      // The browser's recognizer hears one language at a time: the one now in use.
      const r = new SpeechRecognitionImpl();
      r.lang = BCP47[current] || 'en-US';
      r.interimResults = false;
      r.onresult = (e) => {
        const said = e.results[0][0].transcript;
        if (said) send({ text: said });
      };
      r.onerror = () => setError(t('Speech recognition failed — type your reply instead.'));
      r.onend = () => setRecording(false);
      recognition.current = r;
      r.start();
      setRecording(true);
    }
  };

  const end = async () => {
    if (!callId) return;
    turnSeq.current += 1; // a reply still on its way is not played after the call ends
    setBusy(true);
    audioRef.current?.pause();
    window.speechSynthesis?.cancel();
    try {
      setResult(await api.post<Call>(`/voice/sessions/${callId}/end`));
      setCallId(null);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (ended && callId) end();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ended]);

  return (
    <div className="space-y-6 max-w-3xl">
      <PageHeader
        title={t('Test call in your browser')}
        subtitle={t('Play the prospect and talk to Rizzon, your AI agent, before it calls anyone. Uses the same agent, profile and FAQs as real phone calls.')}
      />
      <ErrorBanner message={error} />

      {!callId && !result && (
        <Card className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <Label>{t('Lead (the AI will reference their requirement)')}</Label>
              <Select value={leadId} onChange={(e) => setLeadId(e.target.value)}>
                <option value="">{t('Choose a lead…')}</option>
                {leads.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.prospectName || l.companyName || t('Unnamed')} — {l.requirementTitle || l.sourcePlatform}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label>{t('Starting language')}</Label>
              <LanguageSelect value={language} onChange={setLanguage} />
              <p className="text-xs text-text-muted mt-1.5">
                {naturalVoice && serverStt
                  ? t('Your speech is recognised with automatic language detection (Indian languages and Indian English), so the agent can follow you if you switch.')
                  : t('Your browser recognises one language at a time: ask the agent to switch, and it will listen in that language from its next reply.')}
              </p>
            </div>
          </div>
          <Button size="lg" disabled={!leadId} isLoading={busy} onClick={start} leftIcon={<Headphones className="w-4 h-4" />}>
            {t('Start test call')}
          </Button>
        </Card>
      )}

      {(callId || lines.length > 0) && !result && (
        <Card className="space-y-4">
          {/* Only animate while a call is actually up; a finished transcript gets the still. */}
          <div className="flex items-center gap-3 border-b-[1.5px] border-ink pb-3">
            <AgentAvatar className="w-10 h-10" still={!callId} label={t('Rizzon')} />
            <div className="min-w-0">
              <div className="term-label text-text-primary">{t('RIZZON')}</div>
              <div className="text-xs text-text-secondary">
                {callId ? (busy ? 'Thinking…' : t('On the call — listening')) : t('Call ended')}
                {callId && ` · ${languageName(activeLanguage)}`}
              </div>
            </div>
          </div>
          {callId && <CallWaveform label={t('Test call in progress')} className="py-1" getLevel={getLevel} />}
          <div className="space-y-3 max-h-[50vh] overflow-y-auto pr-1">
            {lines.map((l, i) => l.speaker === 'switch' ? (
              <div key={i} className="flex items-center gap-3 text-xs font-semibold text-accent text-center">
                <span className="h-px flex-1 bg-border-soft" />
                {l.text}
                <span className="h-px flex-1 bg-border-soft" />
              </div>
            ) : (
              <div key={i} className={clsx('flex', l.speaker === 'agent' ? 'justify-start' : 'justify-end')}>
                <div className={clsx('max-w-[85%] px-4 py-2.5 rounded-2xl text-sm', l.speaker === 'agent' ? 'bg-accent-tint/60 rounded-tl-sm' : 'bg-darknav text-white rounded-tr-sm')}>
                  {l.text}
                  <BlockedClaims lines={l.blocked} />
                </div>
              </div>
            ))}
            {busy && <div className="text-xs text-text-muted">{t('Rizzon is thinking…')}</div>}
            <div ref={bottom} />
          </div>
          {callId && (
            <div className="flex gap-2 items-center">
              {micAvailable && (
                <Button
                  variant={recording ? 'danger' : 'secondary'}
                  onClick={toggleMic}
                  disabled={busy}
                  leftIcon={recording ? <Square className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                  className={clsx(recording && 'animate-pulse')}
                >
                  {recording ? t('Stop') : t('Speak')}
                </Button>
              )}
              <form
                className="flex-1 flex gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (text.trim()) send({ text: text.trim() });
                }}
              >
                <Input value={text} onChange={(e) => setText(e.target.value)} placeholder={t('…or type what the prospect says')} disabled={busy || recording} />
                <Button type="submit" variant="outline" disabled={busy || !text.trim()} aria-label={t('Send')}>
                  <Send className="w-4 h-4" />
                </Button>
              </form>
              <Button variant="danger" onClick={end} isLoading={busy && ended} leftIcon={<PhoneOff className="w-4 h-4" />}>
                {t('End')}
              </Button>
            </div>
          )}
          {!micAvailable && callId && (
            <p className="text-xs text-text-muted">{t('Voice input isn\'t available in this browser for this language — type your replies.')}</p>
          )}
        </Card>
      )}

      {result && (
        <Card className="space-y-3">
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold">{t('Call analysed')}</h2>
            {result.interestLevel && <StatusBadge status={result.interestLevel} />}
          </div>
          <p className="text-sm text-text-secondary">{result.summary}</p>
          {result.nextBestAction && (
            <InfoBanner tone="success">
              <strong>{t('Next-best action:')}</strong> {result.nextBestAction}
            </InfoBanner>
          )}
          <div className="flex gap-2">
            <Link to={`/calls/${result.id}`}>
              <Button>{t('View full analysis')}</Button>
            </Link>
            <Button variant="outline" onClick={() => { setResult(null); setLines([]); }}>
              {t('New test call')}
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
};
