import React from 'react';
import { Link } from 'react-router-dom';
import { Compass, PhoneCall, Users } from 'lucide-react';
import { AgentAvatar } from '../../components/ui/AgentAvatar';

export const PITCH = 'AI that finds real work for companies and people, calls to qualify it, and books the meeting.';

export const KhojMark: React.FC<{ className?: string }> = ({ className }) => (
  <span className={`font-display font-bold tracking-tight ${className ?? ''}`}>
    KHOJ.AI <span className="script-indic">खोज.AI</span>
  </span>
);

export const AuthShell: React.FC<{ title: string; subtitle: string; children: React.ReactNode }> = ({ title, subtitle, children }) => (
  <div className="min-h-screen grid lg:grid-cols-2 bg-canvas">
    <div className="hidden lg:flex flex-col justify-between p-12 bg-darknav text-white">
      <KhojMark className="text-2xl text-priority" />
      <div className="space-y-6 max-w-md">
        <AgentAvatar className="w-28 h-28" onDark label="Rizzon, the KHOJ.AI agent" />
        <h2 className="text-3xl font-bold leading-tight">{PITCH}</h2>
        <ul className="space-y-4 text-surface-dim text-sm">
          <li className="flex gap-3">
            <Compass className="w-5 h-5 text-brand shrink-0" /> Reads your website or CV, then finds matching tenders, projects and jobs from public sources, each with its original link.
          </li>
          <li className="flex gap-3">
            <PhoneCall className="w-5 h-5 text-brand shrink-0" /> An AI voice agent calls in English or Indian languages, asks about need, budget and timeline, and writes the follow-up.
          </li>
          <li className="flex gap-3">
            <Users className="w-5 h-5 text-brand shrink-0" /> Companies search people who are open to work and talk to each person's AI agent before booking a real meeting.
          </li>
        </ul>
      </div>
      <p className="text-xs text-surface-dim">
        Only public sources and data you provide. Contact details are never shown to other users.{' '}
        <Link to="/privacy" className="underline hover:text-white">Privacy</Link>
      </p>
    </div>
    <div className="flex items-center justify-center p-6 pt-[calc(1.5rem+env(safe-area-inset-top))]">
      <div className="w-full max-w-md space-y-6">
        <div className="lg:hidden space-y-1">
          <AgentAvatar className="w-12 h-12 mb-2" />
          <KhojMark className="text-xl" />
          <p className="text-xs text-text-secondary">{PITCH}</p>
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
          <p className="text-sm text-text-secondary mt-1">{subtitle}</p>
        </div>
        {children}
        <p className="lg:hidden text-xs text-text-muted text-center">
          <Link to="/privacy" className="underline">Privacy &amp; data</Link>
        </p>
      </div>
    </div>
  </div>
);
