import React from 'react';
import { Compass, PhoneCall, Sparkles } from 'lucide-react';

export const AuthShell: React.FC<{ title: string; subtitle: string; children: React.ReactNode }> = ({ title, subtitle, children }) => (
  <div className="min-h-screen grid lg:grid-cols-2 bg-canvas">
    <div className="hidden lg:flex flex-col justify-between p-12 bg-darknav text-white">
      <div className="flex items-center gap-2.5">
        <span className="w-9 h-9 rounded-xl bg-brand text-slate-950 font-black flex items-center justify-center">▲</span>
        <span className="text-lg font-black tracking-tight">AI Sales Agent</span>
      </div>
      <div className="space-y-6 max-w-md">
        <h2 className="text-3xl font-bold leading-tight">
          From your website to qualified, interested prospects — on autopilot.
        </h2>
        <ul className="space-y-4 text-slate-300 text-sm">
          <li className="flex gap-3">
            <Sparkles className="w-5 h-5 text-brand shrink-0" /> AI reads your website and documents to learn what you sell and who buys it.
          </li>
          <li className="flex gap-3">
            <Compass className="w-5 h-5 text-brand shrink-0" /> Finds public requirement posts on job boards, bidding platforms, forums and social — with the original link.
          </li>
          <li className="flex gap-3">
            <PhoneCall className="w-5 h-5 text-brand shrink-0" /> A multilingual AI voice agent calls, qualifies and hands interested prospects to your team.
          </li>
        </ul>
      </div>
      <p className="text-xs text-slate-500">Leads come only from publicly available sources and customer-provided data, always with source links.</p>
    </div>
    <div className="flex items-center justify-center p-6 pt-[calc(1.5rem+env(safe-area-inset-top))]">
      <div className="w-full max-w-md space-y-6">
        <div className="lg:hidden flex items-center gap-2.5">
          <span className="w-9 h-9 rounded-xl bg-brand text-slate-950 font-black flex items-center justify-center">▲</span>
          <span className="text-lg font-black tracking-tight">AI Sales Agent</span>
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
          <p className="text-sm text-text-secondary mt-1">{subtitle}</p>
        </div>
        {children}
      </div>
    </div>
  </div>
);
