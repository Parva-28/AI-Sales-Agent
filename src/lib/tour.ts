/**
 * The guided tour's content, and whether this person has already been offered it.
 * The tour itself is drawn by components/shell/GuidedTour.tsx.
 *
 * A tour opens with a welcome screen that says in one sentence what the app is for
 * and shows the whole journey as a strip of stages. Each step then lights up one menu
 * item and explains that stage in plain words, and the last screen ends on an action.
 */

export interface TourStep {
  /** The `data-tour` value of the menu item to light up; none puts the card in the middle. */
  target?: string;
  /** Which stage of the journey this step explains, lit as "you are here". */
  stage: number;
  title: string;
  /** The menu item's or button's own name, so people can find it again. */
  menu?: string;
  /** A button on the Overview page rather than a menu item. Skipped when the page doesn't show it. */
  shortcut?: boolean;
  body: string;
  points: string[];
  /** One line on what this stage earns them. */
  why?: string;
  /** Draws an outline of a lead card, labelled, instead of a real or made-up lead. */
  sketch?: boolean;
}

export interface TourAction {
  label: string;
  path: string;
}

export interface Tour {
  headline: string;
  summary: string;
  stages: string[];
  steps: TourStep[];
  primary: TourAction;
  secondary: TourAction;
}

export const COMPANY_TOUR: Tour = {
  headline: 'What is KHOJ.AI?',
  summary: 'KHOJ finds people who are already asking to buy what you sell, and helps you call them.',
  stages: ['Find', 'Check', 'Practise', 'Call', 'Review', 'Follow up'],
  steps: [
    {
      target: 'nav.discover',
      stage: 0,
      title: 'Find buyers',
      menu: 'nav.discover',
      body: 'Tell KHOJ what you sell and where. It searches public posts, tenders and job boards for people asking for exactly that.',
      points: [
        'Type your product and city, then press Search',
        'Every result links to the real post it came from',
        'Nobody is contacted while it searches'
      ],
      why: 'You talk to people who already want to buy, not cold lists.'
    },
    {
      target: 'nav.leads',
      stage: 1,
      title: 'Check who fits',
      menu: 'nav.leads',
      body: 'Every possible buyer it finds lands here, with a match score from 0 to 100 and the reasons behind it.',
      points: [
        'Open one to read the post they wrote',
        'Find contact details from their public website',
        'Add the good ones to a campaign'
      ],
      why: 'You spend your time on the best matches first.',
      sketch: true
    },
    {
      target: 'nav.testCall',
      stage: 2,
      title: 'Practise first',
      menu: 'nav.testCall',
      body: 'Talk to your own AI sales agent in the browser, exactly as a buyer would hear it. Speak or type, in your language.',
      points: [
        'Free, and nobody real is called',
        'It only says what you approved about your business',
        'Got something wrong? Fix your details in Settings'
      ],
      why: 'You know what buyers will hear before any call goes out.'
    },
    {
      target: 'nav.campaigns',
      stage: 3,
      title: 'Let the AI call',
      menu: 'nav.campaigns',
      body: 'A campaign is a list of buyers your AI agent calls for you. It says it is your assistant and that the call is recorded.',
      points: [
        'It calls only the people in the campaign',
        'Only at the hours you choose, skipping Do-Not-Call numbers',
        'Calling unlocks once your business details are approved'
      ],
      why: 'Many first conversations happen without you dialling once.'
    },
    {
      target: 'nav.callOutcomes',
      stage: 4,
      title: 'See how each call went',
      menu: 'nav.callOutcomes',
      body: 'After every call you get the whole conversation written out, a short summary, and what the buyer wants next.',
      points: [
        'Read the transcript or play the recording',
        'See who asked to be called back, and when',
        'If a buyer asks for a person, the call can come to you'
      ],
      why: 'Nothing a buyer says gets lost.'
    },
    {
      target: 'nav.prospects',
      stage: 5,
      title: 'People who said yes',
      menu: 'nav.prospects',
      body: 'Buyers who asked for a meeting, a price or a proposal on a call are collected here. The AI stops calling them, so you take over.',
      points: ['Call back the most interested first', 'See what each one needs and the next step'],
      why: 'This is where calls turn into customers.'
    },
    // The Overview page's three buttons do the first steps in one click.
    {
      target: 'dash.discover',
      stage: 0,
      shortcut: true,
      title: 'Shortcut: find buyers now',
      menu: 'Discover leads',
      body: 'This button opens Lead Discovery straight away, so you can start your first search from here.',
      points: ['The same search as Lead Discovery in the menu', 'Nobody is contacted while it searches'],
      why: 'Your first possible buyers, a minute from now.'
    },
    {
      target: 'dash.import',
      stage: 0,
      shortcut: true,
      title: 'Already have a list?',
      menu: 'Import leads',
      body: 'Bring in buyers you already know from a spreadsheet. They join your leads, ready to check and call.',
      points: [
        'Upload a .csv or Excel file, up to 5,000 rows',
        'Each row needs a phone number or an email',
        'You match the columns before anything is saved'
      ],
      why: 'Your existing contacts get the same AI agent.'
    },
    {
      target: 'dash.campaign',
      stage: 3,
      shortcut: true,
      title: 'Start calling',
      menu: 'New campaign',
      body: 'Create a campaign: pick the buyers, choose the calling hours, and your AI agent calls them for you.',
      points: ['You choose who is called and when', 'Do-Not-Call numbers are always skipped'],
      why: 'Your AI agent starts the conversations, so you do not have to.'
    },
    {
      stage: 6,
      title: 'You are ready',
      body: 'That is the whole journey: find, check, practise, call, review and follow up. Start with the first step. It takes about a minute.',
      points: ['Replay this any time with Website walkthrough at the top']
    }
  ],
  primary: { label: 'Find my first buyers', path: '/discover' },
  secondary: { label: 'Show my progress', path: '/dashboard' }
};

export const INDIVIDUAL_TOUR: Tour = {
  headline: 'What is KHOJ.AI?',
  summary: 'KHOJ finds work that matches your skills, and a personal AI agent answers companies who want to hire you.',
  stages: ['Find work', 'Check fit', 'Get contacted', 'Win'],
  steps: [
    {
      target: 'nav.discover',
      stage: 0,
      title: 'Find work',
      menu: 'nav.discover.individual',
      body: 'Tell KHOJ your skills. It searches freelance sites, job boards and tenders for clients asking for exactly that.',
      points: ['Every result links to the real post', 'Nobody is contacted while it searches'],
      why: 'You reach clients who already need what you do.'
    },
    {
      target: 'nav.leads',
      stage: 1,
      title: 'Check the fit',
      menu: 'nav.leads.individual',
      body: 'Each opportunity shows what the client needs and a match score that explains why it suits you.',
      points: ['Read the original post', 'Use the short pitch written for you'],
      why: 'You apply where you are most likely to win.'
    },
    {
      target: 'nav.matches',
      stage: 2,
      title: 'Companies who want you',
      menu: 'nav.matches.individual',
      body: 'When a company wants to work with you, your personal AI agent answers its first questions for you.',
      points: ['Read every conversation here', 'See which companies are interested'],
      why: 'You never miss an interested client.'
    },
    {
      target: 'nav.myProfile',
      stage: 3,
      title: 'Your profile',
      menu: 'nav.myProfile',
      body: 'This is everything your AI agent knows about you. The better it is, the better your matches.',
      points: ['Keep your skills and experience up to date', 'Choose whether companies can find you'],
      why: 'A clear profile wins more work.'
    },
    {
      stage: 4,
      title: 'You are ready',
      body: 'That is the whole journey: find work, check the fit, get contacted and win. Start with the first step.',
      points: ['Replay this any time with Website walkthrough at the top']
    }
  ],
  primary: { label: 'Find my first gig', path: '/discover' },
  secondary: { label: 'Go to my profile', path: '/my-profile' }
};

// ── Remembering who has seen it ──
// A per-browser convenience: if storage is unavailable the tour is simply not offered
// on its own, rather than on every page load. The walkthrough button always works.
// v2: the longer tour is offered again to people who saw the first, four-step one.

const STORAGE_KEY = 'khoj_tour_v2';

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
