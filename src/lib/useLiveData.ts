/**
 * Keep a screen's data current without the person reloading it.
 *
 * Polling runs only while the tab is visible, so a dashboard left open in a
 * background tab stops asking. A refresh that fails leaves the numbers on
 * screen and reports the error instead of blanking the page — stale data with a
 * warning is more useful than an empty screen.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { errorText } from './api';
import { relativeTime, uiLocale } from './format';

export interface LiveData<T> {
  data: T | null;
  error: string | null;
  /** True only for the first load, when there is nothing to show yet. */
  loading: boolean;
  /** True while a background refresh is in flight. */
  refreshing: boolean;
  updatedAt: Date | null;
  refresh: () => Promise<void>;
}

export function useLiveData<T>(fetcher: () => Promise<T>, intervalMs = 30000): LiveData<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);
  // The fetcher is usually an inline arrow function, so keep the latest one in a
  // ref: the polling effect must not restart on every render.
  const latest = useRef(fetcher);
  latest.current = fetcher;
  const alive = useRef(true);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      const next = await latest.current();
      if (!alive.current) return;
      setData(next);
      setUpdatedAt(new Date());
      setError(null);
    } catch (err) {
      if (alive.current) setError(errorText(err));
    } finally {
      if (alive.current) setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    alive.current = true;
    refresh();
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') refresh();
    }, intervalMs);
    // Catch up as soon as the tab comes back, rather than waiting for the timer.
    const onVisible = () => {
      if (document.visibilityState === 'visible') refresh();
    };
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      alive.current = false;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [refresh, intervalMs]);

  return { data, error, loading: data === null && error === null, refreshing, updatedAt, refresh };
}

/** "just now" / "2 min ago" for a last-updated line, in the interface language. */
export function sinceText(at: Date | null): string {
  if (!at) return '';
  const seconds = Math.round((Date.now() - at.getTime()) / 1000);
  if (seconds < 45) return relativeTime(0);
  if (seconds < 5400) return uiLocale() ? relativeTime(seconds) : `${Math.round(seconds / 60)} min ago`;
  return at.toLocaleTimeString(uiLocale(), { timeStyle: 'short' });
}
