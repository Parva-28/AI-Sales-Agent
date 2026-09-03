import type { AuthUser, AuthState, UserRole } from '../types';

const STORAGE_KEY = 'ai_sales_agent_auth_v1';

/**
 * Deterministic demo personas, one per role. Business/Admin are anchored to the
 * two fictional companies already seeded across the app: "Futurrizon IT Solutions"
 * (the tenant running SharePoint/M365 sales — see VERTICAL_ANCHOR) is the Business
 * workspace, while "Futurrizon Technologies" (the platform vendor — see COMPANY_NAME)
 * is who the platform Admin belongs to.
 */
const ROLE_PERSONAS: Record<UserRole, AuthUser> = {
  individual: {
    id: 'user_individual_001',
    name: 'Jordan Blake',
    email: 'jordan@independent-consulting.example',
    role: 'individual',
    orgName: 'Independent Consultant',
    title: 'Freelance SharePoint Consultant'
  },
  business: {
    id: 'user_business_001',
    name: 'Priya Nandakumar',
    email: 'priya.nandakumar@futurrizon-it.example',
    role: 'business',
    orgName: 'Futurrizon IT Solutions',
    title: 'Head of Sales'
  },
  admin: {
    id: 'user_admin_001',
    name: 'Sam Whitfield',
    email: 'sam.whitfield@futurrizon.example',
    role: 'admin',
    orgName: 'Futurrizon Technologies',
    title: 'Platform Operations Lead'
  }
};

const DEFAULT_STATE: AuthState = {
  isAuthenticated: false,
  user: null
};

class AuthAdapter {
  private getState(): AuthState {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { ...DEFAULT_STATE };
    try {
      return JSON.parse(raw);
    } catch {
      return { ...DEFAULT_STATE };
    }
  }

  private saveState(state: AuthState): void {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  signIn(role: UserRole): AuthUser {
    const user = ROLE_PERSONAS[role];
    this.saveState({ isAuthenticated: true, user });
    return user;
  }

  getCurrentUser(): AuthUser | null {
    return this.getState().user;
  }

  getRole(): UserRole | null {
    return this.getState().user?.role ?? null;
  }

  isAuthenticated(): boolean {
    return this.getState().isAuthenticated;
  }

  signOut(): void {
    localStorage.removeItem(STORAGE_KEY);
  }
}

export const authAdapter = new AuthAdapter();
