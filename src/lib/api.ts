/**
 * HTTP client for the KHOJ.AI API. Attaches the access token, renews it when it
 * expires, normalises errors and broadcasts `asa:unauthorized` when the session
 * has really ended.
 *
 * Access tokens are short-lived. When one expires the client exchanges the
 * refresh token for a new pair and retries the request once, so an expiry is
 * invisible. If the refresh is refused — signed out here or from another
 * device, or the session revoked — both tokens are dropped and the app returns
 * to the sign-in screen.
 */

export const API_BASE_URL =
  ((import.meta.env.VITE_API_BASE_URL as string | undefined) || 'http://localhost:8000/api/v1').replace(/\/$/, '');

// A free ngrok tunnel answers browser requests (the phone app's WebView included) with
// an HTML warning page instead of the API response unless this header is present.
// Any other host ignores it.
const TUNNEL_HEADERS: Record<string, string> = { 'ngrok-skip-browser-warning': '1' };

const NETWORK_RETRY_WAITS_MS = [1000, 2000, 4000];

const TOKEN_KEY = 'asa_token';
const REFRESH_KEY = 'asa_refresh';

export interface SessionTokens {
  token: string;
  refreshToken: string;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* storage unavailable — the session lasts for this page only */
  }
}

export const tokenStore = {
  get: (): string | null => read(TOKEN_KEY),
  getRefresh: (): string | null => read(REFRESH_KEY),
  set(tokens: SessionTokens) {
    write(TOKEN_KEY, tokens.token);
    write(REFRESH_KEY, tokens.refreshToken);
  },
  clear() {
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(REFRESH_KEY);
    } catch {
      /* ignore */
    }
  }
};

// One renewal at a time: several requests failing together must not each start
// their own, which would rotate the refresh token repeatedly and end the session.
let renewal: Promise<boolean> | null = null;

async function renewSession(): Promise<boolean> {
  const refreshToken = tokenStore.getRefresh();
  if (!refreshToken) return false;
  if (!renewal) {
    renewal = (async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: 'POST',
          headers: { ...TUNNEL_HEADERS, 'Content-Type': 'application/json' },
          body: JSON.stringify({ refreshToken })
        });
        if (!res.ok) return false;
        tokenStore.set((await res.json()) as SessionTokens);
        return true;
      } catch {
        return false; // Offline: keep the tokens and let the caller show the network error.
      } finally {
        renewal = null;
      }
    })();
  }
  return renewal;
}

function endSession() {
  tokenStore.clear();
  window.dispatchEvent(new Event('asa:unauthorized'));
}

type Params = Record<string, string | number | boolean | null | undefined>;

export function qs(params?: Params): string {
  if (!params) return '';
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '' && v !== false) search.set(k, String(v));
  });
  const s = search.toString();
  return s ? `?${s}` : '';
}

function errorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === 'object' && 'detail' in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((d) => (d && typeof d === 'object' && 'msg' in d ? String((d as { msg: unknown }).msg) : String(d)))
        .join('; ');
    }
  }
  return fallback;
}

async function rawRequest(method: string, path: string, body?: unknown, renewed = false): Promise<Response> {
  const headers: Record<string, string> = { ...TUNNEL_HEADERS };
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  let payload: BodyInit | undefined;
  if (body instanceof FormData) {
    payload = body;
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }

  // A tunnel that reconnects is offline for a few seconds, and its error page carries no
  // CORS headers, so the browser reports a network failure. Reads are retried through
  // such a blip; anything that changes data is not, so it can never happen twice.
  const waits = method === 'GET' ? NETWORK_RETRY_WAITS_MS : [];
  let res: Response | undefined;
  for (let attempt = 0; !res; attempt++) {
    try {
      res = await fetch(`${API_BASE_URL}${path}`, { method, headers, body: payload });
    } catch {
      if (attempt >= waits.length) throw new ApiError(0, 'Cannot reach the server. Check your connection and try again.');
      await new Promise((resolve) => setTimeout(resolve, waits[attempt]));
    }
  }
  if (res.status === 401 && token) {
    // Renew once, then try again. `renewed` stops a refused renewal looping.
    if (!renewed && path !== '/auth/refresh' && (await renewSession())) {
      return rawRequest(method, path, body, true);
    }
    endSession();
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new ApiError(res.status, errorMessage(data, `Request failed (${res.status})`));
  }
  return res;
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await rawRequest(method, path, body);
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

export const api = {
  get: <T>(path: string, params?: Params) => request<T>('GET', `${path}${qs(params)}`),
  post: <T>(path: string, body?: unknown) => request<T>('POST', path, body),
  put: <T>(path: string, body?: unknown) => request<T>('PUT', path, body),
  patch: <T>(path: string, body?: unknown) => request<T>('PATCH', path, body),
  del: <T = void>(path: string, body?: unknown) => request<T>('DELETE', path, body),
  async blob(path: string): Promise<Blob> {
    const res = await rawRequest('GET', path);
    return res.blob();
  },
  async download(path: string, params: Params | undefined, fallbackName: string): Promise<void> {
    const res = await rawRequest('GET', `${path}${qs(params)}`);
    const disposition = res.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="?([^"]+)"?/);
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement('a');
    a.href = url;
    a.download = match?.[1] || fallbackName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
};

export function errorText(err: unknown): string {
  if (err instanceof ApiError || err instanceof Error) return err.message;
  return 'Something went wrong.';
}
