import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { APP_NAME, COMPANY_NAME, PRODUCT_PROMISE_STATEMENT } from '../config/constants';
import { Button } from '../components/ui/Button';
import { ArrowRight, Lock } from 'lucide-react';

export const SignInPage: React.FC = () => {
  const navigate = useNavigate();
  const [email, setEmail] = useState('demo.operator@futurrizon.example');
  const [password, setPassword] = useState('••••••••••••');

  const handleSignIn = (e: React.FormEvent) => {
    e.preventDefault();
    navigate('/dashboard');
  };

  return (
    <div className="min-h-screen bg-canvas flex flex-col justify-center py-12 sm:px-6 lg:px-8 font-sans">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center space-y-3">
        <div className="w-12 h-12 rounded-card bg-brand text-white font-bold text-xl inline-flex items-center justify-center shadow-xs">
          AI
        </div>
        <h2 className="text-2xl font-bold text-text-primary tracking-tight">
          {APP_NAME}
        </h2>
        <p className="text-xs text-text-secondary max-w-xs mx-auto leading-relaxed">
          {PRODUCT_PROMISE_STATEMENT}
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-surface py-8 px-6 border border-border-hairline rounded-modal shadow-elevated space-y-6">
          <form onSubmit={handleSignIn} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-text-primary mb-1">
                Work Email Address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full px-3 py-2 text-xs bg-canvas border border-border-hairline rounded-ctrl text-text-primary focus-ring"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-text-primary mb-1">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full px-3 py-2 text-xs bg-canvas border border-border-hairline rounded-ctrl text-text-primary focus-ring"
              />
            </div>

            <Button type="submit" variant="brand" size="lg" className="w-full">
              Sign In to Workspace
            </Button>
          </form>

          <div className="relative my-4">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-border-hairline" />
            </div>
            <div className="relative flex justify-center text-xs">
              <span className="px-2 bg-surface text-text-muted">Or instant hackathon access</span>
            </div>
          </div>

          <Button
            variant="secondary"
            size="lg"
            className="w-full"
            rightIcon={<ArrowRight className="w-4 h-4" />}
            onClick={() => navigate('/dashboard')}
          >
            1-Click Demo Login
          </Button>

          <div className="pt-2 text-center text-[11px] text-text-muted flex items-center justify-center gap-1.5">
            <Lock className="w-3 h-3" />
            <span>Compliant Connector Architecture · {COMPANY_NAME}</span>
          </div>
        </div>
      </div>
    </div>
  );
};
