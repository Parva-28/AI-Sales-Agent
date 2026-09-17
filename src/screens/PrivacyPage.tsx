import React from 'react';
import { Link } from 'react-router-dom';
import { KhojMark } from './auth/AuthShell';
import { useAuth } from '../lib/auth';

const SECTIONS: { title: string; body: React.ReactNode }[] = [
  {
    title: 'What we store',
    body: (
      <ul className="list-disc pl-5 space-y-1.5">
        <li>Your account: name, email and a one-way hash of your password (never the password itself).</li>
        <li>
          The text of your CV, website or documents, and the profile the AI builds from it. Uploaded files are read once
          and are not kept; only the extracted text is stored.
        </li>
        <li>Leads: public posts found by discovery (always with the original link) and any list you import yourself.</li>
        <li>Calls: transcripts, the AI's summary and scores, and a link to the recording held by our telephony provider.</li>
        <li>Marketplace activity: matches, conversations with AI agents, and meetings.</li>
        <li>Security records: sign-in times, IP address at sign-up, and an audit log of important actions.</li>
      </ul>
    )
  },
  {
    title: 'Who can see it',
    body: (
      <ul className="list-disc pl-5 space-y-1.5">
        <li>Each workspace's data is visible only to that workspace's members and to platform administrators.</li>
        <li>
          If you are an individual and switch on "Let companies find me", companies see your professional profile
          (headline, skills, experience, availability). Your email and phone number are never shown to them.
        </li>
        <li>We do not sell data or use it for advertising.</li>
      </ul>
    )
  },
  {
    title: 'Services that process it',
    body: (
      <ul className="list-disc pl-5 space-y-1.5">
        <li>AI model providers (OpenRouter, Groq or Google Gemini) read text to understand profiles, score leads and run the AI agent.</li>
        <li>Sarvam AI converts speech to text and text to speech for calls.</li>
        <li>Twilio places phone calls and stores their recordings.</li>
        <li>HubSpot or your own webhook receives lead data only if your workspace connects them.</li>
      </ul>
    )
  },
  {
    title: 'AI phone calls',
    body: (
      <ul className="list-disc pl-5 space-y-1.5">
        <li>The agent says it is an AI assistant, names who it calls for, and says the call may be recorded.</li>
        <li>Anyone who asks not to be called is added to the Do-Not-Call list and is never dialled again by that workspace.</li>
        <li>Workspaces must only call people they are allowed to contact under the law that applies to them.</li>
      </ul>
    )
  },
  {
    title: 'Deleting your data',
    body: (
      <p>
        Go to <strong>Settings → Account → Delete account</strong>. Deleting a workspace removes your login, CV or business text,
        profile, leads, calls, matches and meetings from our database straight away. The audit log keeps the record that
        actions happened but no longer shows who did them. The workspace's call recordings are deleted from Twilio at the same
        time. A team member (not the owner) who deletes their account removes only their own login.
      </p>
    )
  }
];

export const PrivacyPage: React.FC = () => {
  const { status } = useAuth();
  return (
    <div className="min-h-screen bg-canvas px-4 py-8 sm:py-12 pt-[calc(2rem+env(safe-area-inset-top))]">
      <article className="max-w-3xl mx-auto space-y-6">
        <header className="flex items-center justify-between gap-4 border-b-[1.5px] border-ink pb-4">
          <KhojMark className="text-xl" />
          <Link to={status === 'authenticated' ? '/dashboard' : '/login'} className="term-label underline">
            {status === 'authenticated' ? 'Back to app' : 'Sign in'}
          </Link>
        </header>
        <div>
          <h1 className="marker font-display text-2xl font-bold uppercase">Privacy &amp; your data</h1>
          <p className="text-sm text-text-secondary mt-2">
            KHOJ.AI handles CVs, business details and phone calls. This page explains in plain words what is stored, who sees
            it and how to delete it.
          </p>
        </div>
        {SECTIONS.map((s) => (
          <section key={s.title} className="bg-surface border-[1.5px] border-ink p-5 space-y-2 text-sm text-text-primary">
            <h2 className="font-display text-base font-bold uppercase">{s.title}</h2>
            {s.body}
          </section>
        ))}
      </article>
    </div>
  );
};
