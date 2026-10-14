/**
 * Ask KHOJ: a help button in the corner of every page. Ask "how do I…?" in your own
 * words and language; the answer comes from the app's written help guide, and
 * "Show me" opens the page and lights up the button to press, the way the guided
 * tour does. Which button lights up is decided by the server from the guide, never
 * by the AI.
 */
import React, { useEffect, useRef, useState } from 'react';
import { clsx } from 'clsx';
import { ArrowRight, Loader2, MessageCircleQuestion, Send, X } from 'lucide-react';
import { Button } from '../ui/Button';
import { api, errorText } from '../../lib/api';
import { useI18n } from '../../lib/i18n';
import type { ShowMe } from '../../lib/guide';

interface HelpAnswer {
  answer: string | null;
  topicId: string | null;
  title: string | null;
  target: string | null;
  path: string | null;
  /** "ai": phrased by the AI in the person's language; "guide": the written English answer. */
  source: 'ai' | 'guide';
}

interface Turn {
  question: string;
  reply?: HelpAnswer;
  error?: string;
}

const COMPANY_QUESTIONS = [
  'How do I find buyers?',
  'How do I import my own list?',
  'How does the AI call my leads?',
  'Why is AI calling locked?'
];
const INDIVIDUAL_QUESTIONS = ['How do I find work?', 'How do companies contact me?', 'How do I update my profile?'];

export const AskKhoj: React.FC<{ individual: boolean; onShowMe: (request: ShowMe) => void }> = ({ individual, onShowMe }) => {
  const { t, lang } = useI18n();
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState('');
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const suggestions = individual ? INDIVIDUAL_QUESTIONS : COMPANY_QUESTIONS;

  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [turns, busy]);

  // `shown` is the question as the person sees it; a suggestion is sent in its English
  // wording, which the guide's own words can match even when no AI is set up.
  const ask = async (text: string, shown = text) => {
    const q = text.trim();
    if (!q || busy) return;
    setQuestion('');
    setBusy(true);
    setTurns((all) => [...all, { question: shown }]);
    let done: Turn;
    try {
      done = { question: shown, reply: await api.post<HelpAnswer>('/help/ask', { question: q, language: lang }) };
    } catch (e) {
      done = { question: shown, error: errorText(e) };
    }
    setTurns((all) => [...all.slice(0, -1), done]);
    setBusy(false);
  };

  const showMe = (reply: HelpAnswer) => {
    if (!reply.target) return;
    setOpen(false);
    onShowMe({ target: reply.target, path: reply.path || undefined, title: t('Here it is'), body: reply.answer || undefined, label: t('Ask KHOJ') });
  };

  return (
    <>
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="tour-pop-in fixed z-40 right-4 bottom-[calc(1rem+env(safe-area-inset-bottom))] h-11 px-3 flex items-center gap-2 border-[1.5px] border-ink bg-accent text-white shadow-elevated term-label hover:brightness-110 focus-ring"
          aria-label={t('Ask KHOJ')}
        >
          <MessageCircleQuestion className="w-5 h-5" />
          <span className="hidden sm:inline">{t('Ask KHOJ')}</span>
        </button>
      )}

      {open && (
        <div
          role="dialog"
          aria-labelledby="ask-khoj-title"
          className="tour-rise fixed z-40 right-4 left-4 sm:left-auto bottom-[calc(1rem+env(safe-area-inset-bottom))] sm:w-[24rem] max-h-[min(36rem,calc(100vh-6rem))] flex flex-col bg-surface border-[1.5px] border-ink shadow-elevated"
        >
          <div className="flex items-center justify-between gap-2 pl-4 pr-2 py-1.5 border-b-[1.5px] border-ink bg-priority">
            <span id="ask-khoj-title" className="term-label text-ink flex items-center gap-2">
              <MessageCircleQuestion className="w-4 h-4" aria-hidden /> {t('Ask KHOJ')}
            </span>
            <button type="button" onClick={() => setOpen(false)} className="p-1.5 text-ink hover:bg-priority-hover focus-ring" aria-label={t('Close')}>
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="flex-1 min-h-0 overflow-y-auto p-4 space-y-3" aria-live="polite">
            <p className="text-sm text-text-primary leading-relaxed">
              {t('Ask how to do anything in KHOJ, in your own words. I will answer and show you where to click.')}
            </p>
            {turns.length === 0 && <Suggestions items={suggestions} onPick={ask} />}

            {turns.map((turn, i) => (
              <div key={i} className="space-y-2">
                <p className="ml-8 px-3 py-2 text-sm bg-accent text-white border border-ink">{turn.question}</p>
                {turn.error && <p className="mr-8 px-3 py-2 text-sm bg-danger-tint text-ink border border-ink/30">{turn.error}</p>}
                {turn.reply && turn.reply.answer && (
                  <div className="tour-text-next mr-8 px-3 py-2.5 bg-surface-dim border border-ink/30 space-y-2">
                    <p className="text-sm text-text-primary leading-relaxed">{turn.reply.answer}</p>
                    {turn.reply.source === 'guide' && lang !== 'en' && (
                      <p className="text-[11px] text-text-muted">{t('This answer is from the English help guide.')}</p>
                    )}
                    {turn.reply.target && (
                      <Button size="sm" onClick={() => showMe(turn.reply!)} rightIcon={<ArrowRight className="w-3.5 h-3.5" />}>
                        {t('Show me')}
                      </Button>
                    )}
                  </div>
                )}
                {turn.reply && !turn.reply.answer && (
                  <div className="mr-8 px-3 py-2.5 bg-surface-dim border border-ink/30 space-y-2">
                    <p className="text-sm text-text-primary">{t('I could not find that in the help guide. Try one of these:')}</p>
                    <Suggestions items={suggestions} onPick={ask} />
                  </div>
                )}
              </div>
            ))}
            {busy && (
              <p className="flex items-center gap-2 text-sm text-text-muted">
                <Loader2 className="w-4 h-4 animate-spin" /> {t('Looking it up…')}
              </p>
            )}
            <div ref={endRef} />
          </div>

          <form
            className="flex items-center gap-2 p-2 border-t-[1.5px] border-ink bg-surface-dim"
            onSubmit={(e) => {
              e.preventDefault();
              void ask(question);
            }}
          >
            <input
              ref={inputRef}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              maxLength={300}
              placeholder={t('e.g. How do I call my leads?')}
              aria-label={t('Your question')}
              className="flex-1 min-w-0 px-2.5 py-2 text-sm bg-surface border border-ink placeholder:text-text-muted focus:outline-none focus:shadow-xs"
            />
            <button
              type="submit"
              disabled={busy || !question.trim()}
              className={clsx('h-9 w-9 shrink-0 flex items-center justify-center border border-ink bg-accent text-white focus-ring', 'disabled:opacity-50')}
              aria-label={t('Ask')}
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}
    </>
  );
};

const Suggestions: React.FC<{ items: string[]; onPick: (q: string, shown: string) => void }> = ({ items, onPick }) => {
  const { t } = useI18n();
  return (
    <div className="flex flex-wrap gap-1.5">
      {items.map((q) => (
        <button
          key={q}
          type="button"
          onClick={() => onPick(q, t(q))}
          className="px-2.5 py-1.5 text-xs text-left border border-ink bg-surface hover:bg-priority/30 focus-ring"
        >
          {t(q)}
        </button>
      ))}
    </div>
  );
};
