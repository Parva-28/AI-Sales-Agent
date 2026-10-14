/**
 * The guided tour's steps, and whether this person has already been offered it.
 * The tour itself is drawn by components/shell/GuidedTour.tsx.
 */

export interface TourStep {
  /** The `data-tour` value of the element to light up. */
  target: string;
  title: string;
  body: string;
}

export const COMPANY_TOUR: TourStep[] = [
  {
    target: 'nav.discover',
    title: 'Step 1 · Find buyers',
    body:
      'Lead Discovery searches public tenders, job boards and online communities for people asking for what you sell. Every result links to the original post, so you can check it yourself.'
  },
  {
    target: 'nav.leads',
    title: 'Step 2 · Check your leads',
    body:
      'Each lead shows who is asking, what they need, and a score that explains why it fits you. Open one to see the original post and the contact details found for it.'
  },
  {
    target: 'nav.testCall',
    title: 'Step 3 · Hear your AI agent',
    body:
      'Talk to your AI sales agent in the browser before it calls anyone. Speak or type, in your own language. It only says what you have approved.'
  },
  {
    target: 'nav.prospects',
    title: 'Step 4 · Meet interested buyers',
    body:
      'When someone on a call says they are interested, they appear here with a short summary and the next step, ready for you to follow up.'
  }
];

export const INDIVIDUAL_TOUR: TourStep[] = [
  {
    target: 'nav.discover',
    title: 'Step 1 · Find work',
    body:
      'Find Opportunities searches freelance sites, job boards and tenders for work that matches your skills. Every result links to the original post.'
  },
  {
    target: 'nav.leads',
    title: 'Step 2 · Pick your opportunities',
    body: 'Each opportunity shows what the client needs and a score that explains why it suits you, with a short pitch you can use.'
  },
  {
    target: 'nav.matches',
    title: 'Step 3 · Companies interested in you',
    body:
      'When a company wants to work with you, your personal AI agent answers its questions first. You can read every conversation here.'
  },
  {
    target: 'nav.myProfile',
    title: 'Step 4 · Your profile',
    body: 'This is everything your AI agent knows about you. Keep it up to date, and choose whether companies can find you.'
  }
];

// ── Remembering who has seen it ──
// A per-browser convenience: if storage is unavailable the tour is simply not offered
// on its own, rather than on every page load. The help button always works.

const STORAGE_KEY = 'khoj_tour_v1';

export function tourSeen(userId: string | undefined): boolean {
  if (!userId) return true;
  try {
    return localStorage.getItem(`${STORAGE_KEY}:${userId}`) !== null;
  } catch {
    return true;
  }
}

export function markTourSeen(userId: string | undefined, outcome: 'finished' | 'skipped' | 'declined'): void {
  if (!userId) return;
  try {
    localStorage.setItem(`${STORAGE_KEY}:${userId}`, outcome);
  } catch {
    /* storage unavailable: it is offered again next visit, which is harmless */
  }
}

