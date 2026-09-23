import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AuthShell } from './AuthShell';
import { Button } from '../../components/ui/Button';
import { Input, Label } from '../../components/ui/Field';
import { ErrorBanner } from '../../components/ui/Common';
import { useAuth } from '../../lib/auth';
import { useI18n } from '../../lib/i18n';
import { errorText } from '../../lib/api';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await login(email, password);
      navigate((location.state as { from?: string } | null)?.from || '/dashboard', { replace: true });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title={t('auth.signIn')} subtitle={t('Welcome back to KHOJ.AI.')}>
      <form onSubmit={submit} className="space-y-4">
        <ErrorBanner message={error} />
        <div>
          <Label htmlFor="email">{t('Email')}</Label>
          <Input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <Label htmlFor="password">{t('Password')}</Label>
          <Input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <Button type="submit" size="lg" className="w-full" isLoading={loading}>
          {t('auth.signIn')}
        </Button>
      </form>
      <p className="text-sm text-text-secondary text-center">
        {t('New here?')}{' '}
        <Link to="/register" className="text-accent font-semibold hover:underline">
          {t('auth.register')}
        </Link>
      </p>
    </AuthShell>
  );
};
