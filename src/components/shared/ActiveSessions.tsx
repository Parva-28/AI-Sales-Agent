/**
 * Every device signed in as this user, with a way to sign any of them out.
 * Signing out here ends the session on the server, so a lost laptop or phone
 * loses access immediately rather than when its token would have expired.
 */
import React, { useCallback, useEffect, useState } from 'react';
import { api, errorText } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useI18n } from '../../lib/i18n';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { ErrorBanner } from '../ui/Common';

interface ActiveSession {
  id: string;
  current: boolean;
  createdAt: string;
  lastUsedAt: string;
  expiresAt: string;
  userAgent: string;
  ip: string;
}

type Translate = ReturnType<typeof useI18n>['t'];

/** "Chrome on Windows" from a user-agent string, or an honest fallback. */
function describeDevice(userAgent: string, t: Translate): string {
  if (!userAgent) return t('Unknown device');
  const browser =
    /Edg\//.test(userAgent) ? 'Edge'
    : /OPR\//.test(userAgent) ? 'Opera'
    : /Chrome\//.test(userAgent) ? 'Chrome'
    : /Safari\//.test(userAgent) ? 'Safari'
    : /Firefox\//.test(userAgent) ? 'Firefox'
    : t('Browser');
  const platform =
    /Android/.test(userAgent) ? 'Android'
    : /iPhone|iPad/.test(userAgent) ? 'iOS'
    : /Windows/.test(userAgent) ? 'Windows'
    : /Mac OS X/.test(userAgent) ? 'macOS'
    : /Linux/.test(userAgent) ? 'Linux'
    : '';
  return platform ? t('{browser} on {platform}', { browser, platform }) : browser;
}

function when(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

export const ActiveSessions: React.FC = () => {
  const { logout } = useAuth();
  const { t } = useI18n();
  const [sessions, setSessions] = useState<ActiveSession[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.get<{ sessions: ActiveSession[] }>('/auth/sessions');
      setSessions(data.sessions);
      setError(null);
    } catch (err) {
      setError(errorText(err));
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const endOne = async (session: ActiveSession) => {
    setBusy(session.id);
    setError(null);
    try {
      await api.del(`/auth/sessions/${session.id}`);
      if (session.current) {
        await logout();
        return;
      }
      await load();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(null);
    }
  };

  const endOthers = async () => {
    setBusy('others');
    setError(null);
    try {
      await api.post('/auth/sessions/revoke-others');
      await load();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(null);
    }
  };

  const others = (sessions || []).filter((s) => !s.current).length;

  return (
    <Card className="max-w-xl space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-text-primary">{t('Signed-in devices')}</h3>
          <p className="text-xs text-text-muted mt-1">
            {t('Signing a device out takes effect immediately. Changing your password also signs out every other device.')}
          </p>
        </div>
        {others > 0 && (
          <Button variant="secondary" onClick={endOthers} disabled={busy !== null}>
            {busy === 'others' ? t('Signing out…') : t(others > 1 ? 'Sign out {n} others' : 'Sign out {n} other', { n: others })}
          </Button>
        )}
      </div>
      <ErrorBanner message={error} />
      {sessions === null ? (
        <p className="text-sm text-text-muted">{t('Loading…')}</p>
      ) : sessions.length === 0 ? (
        <p className="text-sm text-text-muted">{t('No active sessions.')}</p>
      ) : (
        <ul className="divide-y divide-border-hairline">
          {sessions.map((session) => (
            <li key={session.id} className="py-3 flex items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="text-sm text-text-primary truncate">
                  {describeDevice(session.userAgent, t)}
                  {session.current && <span className="ml-2 text-xs text-success">{t('This device')}</span>}
                </p>
                <p className="text-xs text-text-muted truncate">
                  {session.ip ? `${session.ip} · ` : ''}{t('last used {when}', { when: when(session.lastUsedAt) })}
                </p>
              </div>
              <Button variant="secondary" onClick={() => endOne(session)} disabled={busy !== null}>
                {busy === session.id ? t('Signing out…') : session.current ? t('common.signOut') : t('Sign out device')}
              </Button>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
};
