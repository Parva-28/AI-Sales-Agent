import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { clsx } from 'clsx';
import { Building2, User } from 'lucide-react';
import { AuthShell } from './AuthShell';
import { Button } from '../../components/ui/Button';
import { Input, Label } from '../../components/ui/Field';
import { ErrorBanner } from '../../components/ui/Common';
import { useAuth } from '../../lib/auth';
import { useI18n } from '../../lib/i18n';
import { errorText } from '../../lib/api';

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', password: '', companyName: '', accountType: 'business' });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await register(form);
      navigate('/onboarding', { replace: true });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title={t('auth.register')} subtitle={t('14 days free. No credit card required.')}>
      <form onSubmit={submit} className="space-y-4">
        <ErrorBanner message={error} />
        <div className="grid grid-cols-2 gap-2">
          {[
            { id: 'business', label: t('Company'), icon: Building2, hint: t('Find leads and hire people') },
            { id: 'individual', label: t('Individual'), icon: User, hint: t('Find work with your CV') }
          ].map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => setForm({ ...form, accountType: opt.id })}
              className={clsx(
                'p-3 rounded-2xl border text-left transition-colors',
                form.accountType === opt.id ? 'border-accent bg-accent-tint/50' : 'border-border-hairline bg-surface hover:bg-canvas'
              )}
            >
              <opt.icon className="w-4 h-4 text-accent" />
              <span className="block text-sm font-semibold mt-1.5">{opt.label}</span>
              <span className="block text-xs text-text-muted">{opt.hint}</span>
            </button>
          ))}
        </div>
        <div>
          <Label htmlFor="name">{t('Your name')}</Label>
          <Input id="name" required autoComplete="name" value={form.name} onChange={set('name')} />
        </div>
        <div>
          <Label htmlFor="company" hint={form.accountType === 'business' ? undefined : t('optional — defaults to your name')}>
            {form.accountType === 'business' ? t('Company name') : t('Brand name')}
          </Label>
          <Input id="company" required={form.accountType === 'business'} value={form.companyName} onChange={set('companyName')} />
        </div>
        <div>
          <Label htmlFor="email">{t('Email')}</Label>
          <Input id="email" type="email" required autoComplete="email" value={form.email} onChange={set('email')} />
        </div>
        <div>
          <Label htmlFor="password" hint={t('at least 8 characters')}>{t('Password')}</Label>
          <Input id="password" type="password" required minLength={8} autoComplete="new-password" value={form.password} onChange={set('password')} />
        </div>
        <Button type="submit" size="lg" className="w-full" isLoading={loading}>
          {t('auth.register')}
        </Button>
        <p className="text-xs text-text-muted text-center">
          {t('By continuing you agree to contact people lawfully and honour do-not-call requests, and to how we handle your data in the')}{' '}
          <Link to="/privacy" className="underline">{t('privacy notice')}</Link>.
        </p>
      </form>
      <p className="text-sm text-text-secondary text-center">
        {t('Already have an account?')}{' '}
        <Link to="/login" className="text-accent font-semibold hover:underline">
          {t('auth.signIn')}
        </Link>
      </p>
    </AuthShell>
  );
};
