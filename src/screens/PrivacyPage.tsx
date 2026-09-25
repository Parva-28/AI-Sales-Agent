import React from 'react';
import { Link } from 'react-router-dom';
import { KhojMark } from './auth/AuthShell';
import { useAuth } from '../lib/auth';
import { useI18n } from '../lib/i18n';

// Plain data, translated where it is rendered: t() only works inside a component.
const SECTIONS: { title: string; items: string[] }[] = [
  {
    title: 'What we store',
    items: [
      'Your account: name, email and a one-way hash of your password (never the password itself).',
      'The text of your CV, website or documents, and the profile the AI builds from it. Uploaded files are read once and are not kept; only the extracted text is stored.',
      'Leads: public posts found by discovery (always with the original link) and any list you import yourself.',
      "Calls: transcripts, the AI's summary and scores, and a link to the recording held by our telephony provider.",
      'Marketplace activity: matches, conversations with AI agents, and meetings.',
      'Security records: sign-in times, IP address at sign-up, and an audit log of important actions.'
    ]
  },
  {
    title: 'Who can see it',
    items: [
      "Each workspace's data is visible only to that workspace's members and to platform administrators.",
      'If you are an individual and switch on "Let companies find me", companies see your professional profile (headline, skills, experience, availability). Your email and phone number are never shown to them.',
      'We do not sell data or use it for advertising.'
    ]
  },
  {
    title: 'Services that process it',
    items: [
      'AI model providers (OpenRouter, Groq or Google Gemini) read text to understand profiles, score leads and run the AI agent.',
      'Sarvam AI converts speech to text and text to speech for calls.',
      'Twilio places phone calls and stores their recordings.',
      'HubSpot, Zoho CRM, Pipedrive or your own webhook receive lead data only if your workspace connects them.'
    ]
  },
  {
    title: 'AI phone calls',
    items: [
      'The agent says it is an AI assistant, names who it calls for, and says the call may be recorded.',
      'Anyone who asks not to be called is added to the Do-Not-Call list and is never dialled again by that workspace.',
      'Workspaces must only call people they are allowed to contact under the law that applies to them.'
    ]
  }
];

const DELETE_PATH = 'Settings → Account → Delete account';

export const PrivacyPage: React.FC = () => {
  const { t } = useI18n();
  const { status } = useAuth();
  // The sentence is translated whole; the bold settings path goes wherever {path} falls in it.
  const goTo = t('Go to {path}.').split('{path}');
  return (
    <div className="min-h-screen bg-canvas px-4 py-8 sm:py-12 pt-[calc(2rem+env(safe-area-inset-top))]">
      <article className="max-w-3xl mx-auto space-y-6">
        <header className="flex items-center justify-between gap-4 border-b-[1.5px] border-ink pb-4">
          <KhojMark className="text-xl" />
          <Link to={status === 'authenticated' ? '/dashboard' : '/login'} className="term-label underline">
            {status === 'authenticated' ? t('Back to app') : t('Sign in')}
          </Link>
        </header>
        <div>
          <h1 className="marker font-display text-2xl font-bold uppercase">{t('Privacy & your data')}</h1>
          <p className="text-sm text-text-secondary mt-2">
            {t('KHOJ.AI handles CVs, business details and phone calls. This page explains in plain words what is stored, who sees it and how to delete it.')}
          </p>
        </div>
        {SECTIONS.map((s) => (
          <section key={s.title} className="bg-surface border-[1.5px] border-ink p-5 space-y-2 text-sm text-text-primary">
            <h2 className="font-display text-base font-bold uppercase">{t(s.title)}</h2>
            <ul className="list-disc pl-5 space-y-1.5">
              {s.items.map((item) => (
                <li key={item}>{t(item)}</li>
              ))}
            </ul>
          </section>
        ))}
        <section className="bg-surface border-[1.5px] border-ink p-5 space-y-2 text-sm text-text-primary">
          <h2 className="font-display text-base font-bold uppercase">{t('Deleting your data')}</h2>
          <p>
            {goTo[0]}
            <strong>{t(DELETE_PATH)}</strong>
            {goTo[1]}{' '}
            {t("Deleting a workspace removes your login, CV or business text, profile, leads, calls, matches and meetings from our database straight away. The audit log keeps the record that actions happened but no longer shows who did them. The workspace's call recordings are deleted from Twilio at the same time. A team member (not the owner) who deletes their account removes only their own login.")}
          </p>
        </section>
      </article>
    </div>
  );
};
