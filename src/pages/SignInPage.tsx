import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { COMPANY_NAME, PRODUCT_PROMISE_STATEMENT } from '../config/constants';
import { authAdapter } from '../services/authAdapter';
import type { UserRole } from '../types';
import { Button } from '../components/ui/Button';
import { ArrowRight, Lock, User, Building2, ShieldCheck, Check } from 'lucide-react';

const ROLE_OPTIONS: { role: UserRole; label: string; description: string; icon: React.ReactNode }[] = [
  {
    role: 'individual',
    label: 'Individual',
    description: 'Solo workspace — your own leads, calls & campaigns.',
    icon: <User className="w-4 h-4" />
  },
  {
    role: 'business',
    label: 'Business',
    description: 'Team workspace — manage reps, assign leads, org analytics.',
    icon: <Building2 className="w-4 h-4" />
  },
  {
    role: 'admin',
    label: 'Admin',
    description: 'Platform oversight — tenants, billing, system health.',
    icon: <ShieldCheck className="w-4 h-4" />
  }
];

export const SignInPage: React.FC = () => {
  const navigate = useNavigate();
  const [selectedRole, setSelectedRole] = useState<UserRole>('individual');
  const [email, setEmail] = useState('demo.operator@futurrizon.example');
  const [password, setPassword] = useState('••••••••••••');

  const enterWorkspace = () => {
    authAdapter.signIn(selectedRole);
    navigate('/dashboard');
  };

  const handleSignIn = (e: React.FormEvent) => {
    e.preventDefault();
    enterWorkspace();
  };

  return (
    <div className="min-h-screen bg-canvas flex flex-col justify-center py-12 sm:px-6 lg:px-8 font-sans relative overflow-hidden">
      {/* Soft Purple Ambient Glowing Orbs matching Screenshot 2 */}
      <div className="absolute top-10 left-10 w-96 h-96 rounded-full bg-purple-300/25 blur-3xl pointer-events-none -z-10" />
      <div className="absolute bottom-10 right-10 w-96 h-96 rounded-full bg-purple-300/30 blur-3xl pointer-events-none -z-10" />
      <div className="absolute top-1/2 right-1/4 w-64 h-64 rounded-full bg-brand/15 blur-3xl pointer-events-none -z-10" />

      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center space-y-3 z-10">
        <div className="w-12 h-12 rounded-2xl bg-brand text-slate-950 font-black text-xl inline-flex items-center justify-center shadow-md shadow-brand/25">
          ▲
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          Welcome back to our CRM
        </h2>
        <p className="text-xs text-text-secondary max-w-xs mx-auto leading-relaxed">
          {PRODUCT_PROMISE_STATEMENT}
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md z-10">
        <div className="bg-surface py-8 px-6 sm:px-8 border border-border-hairline rounded-3xl shadow-card space-y-6">
          {/* Role Selector */}
          <div className="space-y-2.5">
            <label className="block text-xs font-bold text-slate-800 uppercase tracking-wider">
              Choose your workspace
            </label>
            <div className="space-y-2">
              {ROLE_OPTIONS.map((opt) => {
                const isSelected = selectedRole === opt.role;
                return (
                  <button
                    key={opt.role}
                    type="button"
                    onClick={() => setSelectedRole(opt.role)}
                    className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl border text-left transition-all focus-ring cursor-pointer ${
                      isSelected
                        ? 'bg-[#F4FDCE] border-brand text-slate-950 shadow-xs'
                        : 'bg-slate-50/70 border-border-hairline hover:bg-slate-100/70'
                    }`}
                  >
                    <span
                      className={`w-7 h-7 rounded-xl flex items-center justify-center shrink-0 transition-all ${
                        isSelected ? 'bg-brand text-slate-950 font-bold shadow-xs' : 'bg-surface text-text-muted border border-border-hairline'
                      }`}
                    >
                      {opt.icon}
                    </span>
                    <span className="flex-1 min-w-0">
                      <span className="flex items-center gap-1.5">
                        <span className="text-xs font-bold text-slate-900">{opt.label}</span>
                      </span>
                      <span className="block text-[11px] text-text-secondary leading-snug mt-0.5">
                        {opt.description}
                      </span>
                    </span>
                    {isSelected && <Check className="w-4 h-4 text-slate-950 stroke-[3] shrink-0" />}
                  </button>
                );
              })}
            </div>
          </div>

          <form onSubmit={handleSignIn} className="space-y-4 pt-2 border-t border-border-hairline">
            <div className="pt-2">
              <label className="block text-xs font-bold text-slate-800 mb-1">
                Work Email Address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full px-3.5 py-2.5 text-xs bg-slate-50/70 border border-border-hairline rounded-xl text-text-primary focus:bg-white focus:border-accent focus:ring-2 focus:ring-accent/15 transition-all outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-800 mb-1">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full px-3.5 py-2.5 text-xs bg-slate-50/70 border border-border-hairline rounded-xl text-text-primary focus:bg-white focus:border-accent focus:ring-2 focus:ring-accent/15 transition-all outline-none"
              />
            </div>

            <Button type="submit" variant="brand" size="lg" className="w-full rounded-2xl py-3 shadow-xs font-bold text-sm">
              Sign In as {ROLE_OPTIONS.find((o) => o.role === selectedRole)?.label}
            </Button>
          </form>

          <div className="relative my-4">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-border-hairline" />
            </div>
            <div className="relative flex justify-center text-xs">
              <span className="px-2.5 bg-surface text-text-muted font-medium">Or instant hackathon access</span>
            </div>
          </div>

          <Button
            variant="secondary"
            size="lg"
            className="w-full rounded-2xl py-3 font-bold text-sm"
            rightIcon={<ArrowRight className="w-4 h-4" />}
            onClick={enterWorkspace}
          >
            1-Click Demo Login
          </Button>

          <div className="pt-2 text-center text-[11px] text-text-muted flex items-center justify-center gap-1.5 font-medium">
            <Lock className="w-3 h-3 text-slate-400" />
            <span>Compliant Connector Architecture · {COMPANY_NAME}</span>
          </div>
        </div>
      </div>
    </div>
  );
};
