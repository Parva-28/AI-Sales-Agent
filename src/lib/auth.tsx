import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { api, tokenStore, type SessionTokens } from './api';
import type { SessionInfo, Tenant, User, ValidationStatus } from './types';
import { FullPageSpinner } from '../components/ui/Common';

interface AuthState {
  status: 'loading' | 'authenticated' | 'anonymous';
  user: User | null;
  tenant: Tenant | null;
  onboardingComplete: boolean;
  validationStatus: ValidationStatus;
}

interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  register: (data: { name: string; email: string; password: string; companyName: string; accountType: string }) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  setTenant: (tenant: Tenant) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const ANON: AuthState = { status: 'anonymous', user: null, tenant: null, onboardingComplete: false, validationStatus: 'pending' };

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [state, setState] = useState<AuthState>({ ...ANON, status: tokenStore.get() ? 'loading' : 'anonymous' });

  const refresh = useCallback(async () => {
    if (!tokenStore.get()) {
      setState(ANON);
      return;
    }
    try {
      const me = await api.get<SessionInfo>('/auth/me');
      setState({ status: 'authenticated', ...me });
    } catch {
      tokenStore.clear();
      setState(ANON);
    }
  }, []);

  useEffect(() => {
    refresh();
    const onUnauthorized = () => setState(ANON);
    window.addEventListener('asa:unauthorized', onUnauthorized);
    return () => window.removeEventListener('asa:unauthorized', onUnauthorized);
  }, [refresh]);

  const acceptSession = async (res: SessionTokens) => {
    tokenStore.set(res);
    await refresh();
  };

  const value: AuthContextValue = {
    ...state,
    login: async (email, password) => acceptSession(await api.post('/auth/login', { email, password })),
    register: async (data) => acceptSession(await api.post('/auth/register', data)),
    logout: async () => {
      // Ends the session on the server, so the tokens stop working even if a
      // copy of them exists somewhere else. A failure here still signs out here.
      try {
        await api.post('/auth/logout');
      } catch {
        /* already expired, revoked, or offline */
      }
      tokenStore.clear();
      setState(ANON);
    },
    refresh,
    setTenant: (tenant) => setState((s) => ({ ...s, tenant }))
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}

export const RequireAuth: React.FC = () => {
  const { status, user, onboardingComplete } = useAuth();
  const location = useLocation();
  if (status === 'loading') return <FullPageSpinner />;
  if (status === 'anonymous') return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  // A platform admin runs the platform, not a workspace: there is no business to
  // describe, so onboarding would never complete and the console would be
  // unreachable. Send them to their own console instead.
  if (user?.role === 'platform_admin') {
    return location.pathname === '/onboarding' || location.pathname === '/dashboard'
      ? <Navigate to="/admin" replace />
      : <Outlet />;
  }
  if (!onboardingComplete && location.pathname !== '/onboarding') return <Navigate to="/onboarding" replace />;
  return <Outlet />;
};

export const RequireAdmin: React.FC = () => {
  const { user } = useAuth();
  if (user?.role !== 'platform_admin') return <Navigate to="/dashboard" replace />;
  return <Outlet />;
};

export const PublicOnly: React.FC = () => {
  const { status } = useAuth();
  if (status === 'loading') return <FullPageSpinner />;
  if (status === 'authenticated') return <Navigate to="/dashboard" replace />;
  return <Outlet />;
};
