/**
 * The key moments of a call, for the call page's replay: where the buyer pushed
 * back, showed interest, asked for a callback or a person, where the language
 * changed, and where KHOJ stopped the agent saying something unapproved.
 *
 * Every moment comes from what the live call itself recorded on its transcript
 * lines (the agent's objection flag and decided outcome, transfer and booking
 * steps, language switches, blocked claims) — nothing is inferred afterwards.
 * Each one's note says which of the agent's rules it followed, in the words of the
 * agent's own instructions.
 */
import type { Call, TranscriptLine } from './types';

export type MomentKind =
  | 'objection'
  | 'interested'
  | 'callback'
  | 'person'
  | 'not_interested'
  | 'do_not_call'
  | 'transfer'
  | 'booking'
  | 'language'
  | 'blocked'
  | 'voicemail';

export interface Moment {
  kind: MomentKind;
  /** The transcript line to jump to: usually what the buyer said. */
  line: number;
  /** The agent's answer to it, lit up with it, if there is one. */
  reply?: number;
  /** English key for t(): the moment's name and why the agent did what it did. */
  label: string;
  note: string;
  /** Filled into the note, e.g. the language switched to. */
  vars?: Record<string, string>;
}

const INTENT: Partial<Record<string, { kind: MomentKind; label: string; note: string }>> = {
  interested: {
    kind: 'interested',
    label: 'Showed interest',
    note: 'The buyer asked for a meeting, a price, details or a proposal. The agent stopped asking questions and arranged the next step with your team.'
  },
  callback: {
    kind: 'callback',
    label: 'Asked for a callback',
    note: 'The buyer asked to talk later. The agent agreed and confirmed a time, so the call back is scheduled.'
  },
  handoff: {
    kind: 'person',
    label: 'Asked for a person',
    note: 'The buyer wanted a real person. The agent put them through if live transfers were on; otherwise it said your team will contact them shortly.'
  },
  not_interested: {
    kind: 'not_interested',
    label: 'Not interested',
    note: 'The buyer was clearly not interested. The agent thanked them and ended the call without pushing.'
  },
  do_not_call: {
    kind: 'do_not_call',
    label: 'Asked not to be called',
    note: 'The buyer asked not to be called again. The agent apologised, and the number went on your Do-Not-Call list.'
  }
};

// The booking-link exchange, as the call recorded it (services/booking.py).
const BOOKING: Record<string, string> = {
  booking_consent: 'The buyer agreed to get a link by text to pick a meeting time with your team.',
  booking_declined: 'The buyer did not agree to a text, so nothing was sent.',
  booking_unavailable: 'The booking link could not be texted, so the agent arranged for your team to follow up.'
};

/** The buyer's last line before `index`, or -1. */
function buyerBefore(lines: TranscriptLine[], index: number): number {
  for (let i = index - 1; i >= 0; i--) if (lines[i].speaker === 'prospect') return i;
  return -1;
}

export function callMoments(call: Call, languageName: (code: string) => string): Moment[] {
  const lines = call.transcript || [];
  const moments: Moment[] = [];
  // Calls from before the outcome was kept on its line: the agent's last, closing line.
  const intentOnALine = lines.some((l) => l.intent);
  const closing = intentOnALine ? -1 : lines.map((l) => l.speaker).lastIndexOf('agent');

  lines.forEach((l, i) => {
    if (l.speaker === 'agent') {
      if (l.kind === 'voicemail') {
        moments.push({ kind: 'voicemail', line: i, label: 'Voicemail left', note: 'Nobody answered, so the agent left a short voicemail.' });
        return;
      }
      const buyer = buyerBefore(lines, i);
      if (l.objection && buyer >= 0)
        moments.push({
          kind: 'objection',
          line: buyer,
          reply: i,
          label: 'Objection',
          note: 'The buyer hesitated or pushed back. The agent acknowledged it and answered it briefly, as its rules say, then carried on.'
        });
      const intent = l.intent || (i === closing ? call.agentOutcome || undefined : undefined);
      const found = intent ? INTENT[intent] : undefined;
      if (found) moments.push({ ...found, line: buyer >= 0 ? buyer : i, reply: buyer >= 0 ? i : undefined });
      if (l.blocked?.length)
        moments.push({
          kind: 'blocked',
          line: i,
          label: 'Unapproved claim stopped',
          note: 'The agent began to say something that is not in your approved business details. KHOJ removed it before it was spoken.'
        });
    } else if (l.speaker === 'system') {
      if (l.kind === 'transfer' || l.kind === 'transfer_connected' || l.kind === 'transfer_failed')
        moments.push({
          kind: 'transfer',
          line: i,
          label: l.kind === 'transfer_connected' ? 'Put through to a person' : l.kind === 'transfer_failed' ? 'Transfer not taken' : 'Transfer started',
          note:
            l.kind === 'transfer_connected'
              ? 'Your colleague pressed 1 and took the call. The AI left the conversation.'
              : l.kind === 'transfer_failed'
              ? 'Nobody took the transfer, so the AI came back on the line and arranged a call back.'
              : 'The buyer asked for a person and live transfers were on, so the AI rang your colleague.'
        });
      else if (l.kind && BOOKING[l.kind])
        moments.push({ kind: 'booking', line: i, label: 'Booking link', note: BOOKING[l.kind] });
    }
  });

  for (const e of call.languageEvents || [])
    moments.push({
      kind: 'language',
      line: e.turn,
      label: 'Language switched',
      note: 'The buyer spoke {language}, so the agent switched to it.',
      vars: { language: languageName(e.to) }
    });

  return moments.filter((m) => m.line >= 0 && m.line < lines.length).sort((a, b) => a.line - b.line);
}
