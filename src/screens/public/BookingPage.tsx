import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { CalendarCheck, CalendarClock, ExternalLink, Loader2 } from 'lucide-react';
import { API_BASE_URL } from '../../lib/api';
import type { PublicBooking } from '../../lib/types';
import { useI18n } from '../../lib/i18n';

/**
 * The page a prospect opens from the booking text. Public: no session, and the
 * API tells it only a first name, the company and the Calendly link.
 *
 * Loading it records nothing — link previews fetch it too. Once it has loaded
 * in a browser it reports one open. When Calendly's embed says a time was
 * booked, the page asks the backend to confirm that with Calendly and only
 * then says "booked".
 */

const CALENDLY_ORIGIN = 'https://calendly.com';
const WIDGET_SCRIPT = 'https://assets.calendly.com/assets/external/widget.js';
const CONFIRM_RETRY_MS = [2000, 4000, 8000];

declare global {
  interface Window {
    Calendly?: {
      initInlineWidget: (options: {
        url: string;
        parentElement: HTMLElement;
        prefill?: { name?: string };
        utm?: { utmSource?: string; utmMedium?: string; utmCampaign?: string; utmContent?: string };
      }) => void;
    };
  }
}

type Confirm = 'idle' | 'checking' | 'pending' | 'failed';

async function call<T>(method: string, path: string, body?: unknown): Promise<{ status: number; data: T | null }> {
  const res = await fetch(`${API_BASE_URL}/public/booking/${path}`, {
    method,
    headers: { 'ngrok-skip-browser-warning': '1', ...(body ? { 'Content-Type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined
  });
  const text = await res.text();
  return { status: res.status, data: text ? (JSON.parse(text) as T) : null };
}

function loadWidgetScript(): Promise<void> {
  if (window.Calendly) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${WIDGET_SCRIPT}"]`);
    const script = existing || document.createElement('script');
    script.addEventListener('load', () => resolve());
    script.addEventListener('error', () => reject(new Error('Calendly did not load')));
    if (!existing) {
      script.src = WIDGET_SCRIPT;
      script.async = true;
      document.body.appendChild(script);
    }
  });
}

const when = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { weekday: 'long', day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit' });

const Shell: React.FC<{ company?: string; children: React.ReactNode }> = ({ company, children }) => (
  <div className="min-h-screen bg-canvas text-text-primary">
    <div className="max-w-3xl mx-auto px-4 py-6 sm:py-10 space-y-5">
      {company && <p className="text-xs font-semibold uppercase tracking-wider text-text-muted">{company}</p>}
      {children}
    </div>
  </div>
);

export const BookingPage: React.FC = () => {
  const { t } = useI18n();
  const { token = '' } = useParams<{ token: string }>();
  const [info, setInfo] = useState<PublicBooking | null>(null);
  const [missing, setMissing] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const [widgetFailed, setWidgetFailed] = useState(false);
  const [widgetReady, setWidgetReady] = useState(false);
  const [confirm, setConfirm] = useState<Confirm>('idle');
  const widget = useRef<HTMLDivElement>(null);
  const opened = useRef(false);
  const reported = useRef(false);

  useEffect(() => {
    document.title = 'Book a time';
    call<PublicBooking>('GET', encodeURIComponent(token))
      .then(({ status, data }) => {
        if (status === 404) setMissing(true);
        else if (status !== 200 || !data) setLoadError(true);
        else setInfo(data);
      })
      .catch(() => setLoadError(true));
  }, [token]);

  // One open per page load, sent by the browser itself — never by the GET.
  useEffect(() => {
    if (!info || info.status !== 'open' || opened.current) return;
    opened.current = true;
    call('POST', `${encodeURIComponent(token)}/opened`).catch(() => undefined);
  }, [info, token]);

  useEffect(() => {
    if (!info?.calendlyUrl || info.status !== 'open') return;
    let cancelled = false;
    loadWidgetScript()
      .then(() => {
        if (!cancelled && widget.current && window.Calendly) {
          // React renders no children here, so clearing it is safe; it stops a
          // second mount (development strict mode) adding a second calendar.
          widget.current.innerHTML = '';
          // The token rides in the URL and, again, in Calendly's own utm option: it is
          // what ties the booking to this invite when the backend checks it later.
          window.Calendly.initInlineWidget({
            url: info.calendlyUrl as string,
            parentElement: widget.current,
            prefill: info.firstName ? { name: info.firstName } : {},
            utm: { utmSource: 'khoj', utmMedium: 'sms', utmCampaign: 'booking', utmContent: token }
          });
          setWidgetReady(true);
        }
      })
      .catch(() => setWidgetFailed(true));
    return () => {
      cancelled = true;
    };
  }, [info, token]);

  const verify = useCallback(
    async (eventUri: string, inviteeUri: string) => {
      setConfirm('checking');
      for (let attempt = 0; attempt <= CONFIRM_RETRY_MS.length; attempt++) {
        try {
          const { status, data } = await call<{ status: string; meetingStartAt: string | null }>(
            'POST',
            `${encodeURIComponent(token)}/scheduled`,
            { eventUri, inviteeUri }
          );
          if (status === 200 && data?.status === 'booked') {
            setInfo((prev) => (prev ? { ...prev, status: 'booked', meetingStartAt: data.meetingStartAt } : prev));
            setConfirm('idle');
            return;
          }
          if (status === 400 || status === 410) break; // retrying cannot help
        } catch {
          /* network: try again */
        }
        if (attempt < CONFIRM_RETRY_MS.length) {
          setConfirm('pending');
          await new Promise((resolve) => setTimeout(resolve, CONFIRM_RETRY_MS[attempt]));
        }
      }
      setConfirm('failed');
    },
    [token]
  );

  // Calendly's embed announces a booking with a postMessage. It is a claim, not
  // a fact: the backend checks it with Calendly before anything says "booked".
  useEffect(() => {
    const onMessage = (e: MessageEvent) => {
      if (e.origin !== CALENDLY_ORIGIN || reported.current) return;
      const data = e.data as { event?: string; payload?: { event?: { uri?: string }; invitee?: { uri?: string } } };
      if (data?.event !== 'calendly.event_scheduled') return;
      const eventUri = data.payload?.event?.uri;
      const inviteeUri = data.payload?.invitee?.uri;
      if (!eventUri || !inviteeUri) return;
      reported.current = true;
      verify(eventUri, inviteeUri);
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, [verify]);

  if (missing) {
    return (
      <Shell>
        <h1 className="text-xl font-semibold">{t('This link is not valid')}</h1>
        <p className="text-sm text-text-secondary">{t('Please check the link in your text message, or reply to it and we will help.')}</p>
      </Shell>
    );
  }
  if (loadError) {
    return (
      <Shell>
        <h1 className="text-xl font-semibold">{t('We could not load this page')}</h1>
        <p className="text-sm text-text-secondary">{t('Please check your connection and try again in a moment.')}</p>
      </Shell>
    );
  }
  if (!info) {
    return (
      <Shell>
        <div className="flex justify-center py-20">
          <Loader2 className="w-6 h-6 animate-spin text-accent" />
        </div>
      </Shell>
    );
  }

  const hello = info.firstName ? t('Hi {name},', { name: info.firstName }) : t('Hi,');

  if (info.status === 'booked') {
    return (
      <Shell company={info.companyName}>
        <div className="bg-surface border-[1.5px] border-ink rounded-2xl p-6 space-y-3 text-center">
          <CalendarCheck className="w-10 h-10 text-success mx-auto" />
          <h1 className="text-xl font-semibold">{t('You’re booked')}</h1>
          {info.meetingStartAt && <p className="text-base font-semibold">{when(info.meetingStartAt)}</p>}
          <p className="text-sm text-text-secondary">
            {t('Calendly has emailed you the details. To change the time, use the link in that email.')}
          </p>
        </div>
      </Shell>
    );
  }

  if (info.status !== 'open' || !info.calendlyUrl) {
    return (
      <Shell company={info.companyName}>
        <h1 className="text-xl font-semibold">{info.status === 'expired' ? t('This booking link has expired') : t('Booking is unavailable right now')}</h1>
        <p className="text-sm text-text-secondary">
          {t('Reply to the text message you received and {company} will arrange a time with you.', { company: info.companyName })}
        </p>
      </Shell>
    );
  }

  return (
    <Shell company={info.companyName}>
      <div className="space-y-1">
        <h1 className="text-xl sm:text-2xl font-semibold">{t('{hello} choose a time that suits you', { hello })}</h1>
        <p className="text-sm text-text-secondary">{t('Pick any open slot to talk with the {company} team.', { company: info.companyName })}</p>
      </div>

      {confirm !== 'idle' && (
        <div className="flex items-start gap-2 bg-accent-tint/60 border border-accent rounded-xl p-3 text-sm" role="status">
          {confirm === 'failed' ? (
            <CalendarClock className="w-4 h-4 mt-0.5 shrink-0 text-accent" />
          ) : (
            <Loader2 className="w-4 h-4 mt-0.5 shrink-0 animate-spin text-accent" />
          )}
          <span>
            {confirm === 'failed'
              ? t('Calendly has your booking and will email you a confirmation. We could not confirm it on our side yet — our team will see it shortly.')
              : t('Thanks — confirming your booking with Calendly…')}
          </span>
        </div>
      )}

      <div
        className="relative bg-surface border border-border-hairline rounded-2xl overflow-hidden"
        style={{ minWidth: 280, height: 720 }}
      >
        {!widgetReady && !widgetFailed && (
          <div className="absolute inset-0 flex justify-center pt-20">
            <Loader2 className="w-6 h-6 animate-spin text-accent" />
          </div>
        )}
        {/* Calendly draws its iframe in here; React never renders children into it. */}
        <div ref={widget} className="h-full" />
      </div>

      <a
        href={info.calendlyUrl}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-1.5 text-sm font-semibold text-accent hover:underline"
      >
        {widgetFailed ? t('Open the booking calendar') : t('Trouble seeing the calendar? Open it in Calendly')}
        <ExternalLink className="w-3.5 h-3.5" />
      </a>
    </Shell>
  );
};
