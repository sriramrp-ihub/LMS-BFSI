import create from 'zustand';
import { authApi } from './auth.api';
import { setAuthRuntimeHooks } from './auth.client';
import type { User, Role } from './auth.types';

type AuthState = {
  user: User | null;
  role: Role | null;
  permissions: string[];
  accessToken: string | null; // stored in memory only
  sessions: import('./auth.types').SessionRead[];
  isAuthenticated: boolean;
  isLoading: boolean;
  isInitializingAuth: boolean;
  isRefreshing: boolean;
  authMessage: string | null;
  hasInitializedAuth: boolean;
  initializeAuth: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  refresh: () => Promise<void>;
  setUser: (u: User) => void;
  clearAuth: (message?: string | null) => void;
  clearAuthMessage: () => void;
  refreshAccessToken: () => Promise<string | null>;
};

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  role: null,
  permissions: [],
  accessToken: null,
  sessions: [],
  isAuthenticated: false,
  isLoading: false,
  isInitializingAuth: false,
  isRefreshing: false,
  authMessage: null,
  hasInitializedAuth: false,

  async initializeAuth() {
    if (get().hasInitializedAuth || get().isInitializingAuth) return;

    set({ isInitializingAuth: true, authMessage: null });
    try {
      // Silent bootstrap: try refresh + me, remain logged out on failure.
      const token = await get().refreshAccessToken();
      if (!token) {
        set({ hasInitializedAuth: true });
        return;
      }

      const me = await authApi.me({ suppressAuthInvalid: true });
      set({
        user: me.user,
        role: me.user.role,
        permissions: [],
        sessions: me.sessions,
        isAuthenticated: true,
        hasInitializedAuth: true,
      });
    } catch {
      set({ hasInitializedAuth: true });
      // Silent failure by requirement.
      get().clearAuth(null);
    } finally {
      set({ isInitializingAuth: false });
    }
  },

  async login(email: string, password: string) {
    set({ isLoading: true, authMessage: null });
    try {
      const result = await authApi.login({ email, password });
      const tokens = result.tokens;
      if (!tokens) throw new Error('Login succeeded without tokens');

      set({
        accessToken: tokens.access_token,
        user: result.user,
        role: result.user.role,
        permissions: [],
        isAuthenticated: true,
      });

      const me = await authApi.me();
      set({ user: me.user, role: me.user.role, sessions: me.sessions, permissions: [], isAuthenticated: true });
    } finally {
      set({ isLoading: false });
    }
  },

  async logout() {
    set({ isLoading: true });
    try {
      await authApi.logout();
    } finally {
      get().clearAuth(null);
      set({ isLoading: false });
    }
  },

  async logoutAll() {
    set({ isLoading: true });
    try {
      await authApi.logoutAll();
    } finally {
      get().clearAuth('You have been signed out on all devices.');
      set({ isLoading: false });
    }
  },

  async refreshAccessToken() {
    if (get().isRefreshing) {
      // The request layer already deduplicates refresh attempts. Returning null here
      // avoids kicking off duplicate refreshes from store-level calls.
      return get().accessToken;
    }

    set({ isRefreshing: true });
    try {
      const result = await authApi.refresh();
      const tokens = result.tokens;
      if (!tokens) return null;

      set({
        accessToken: tokens.access_token,
        user: result.user,
        role: result.user.role,
        permissions: [],
        isAuthenticated: true,
      });
      return tokens.access_token;
    } catch {
      return null;
    } finally {
      set({ isRefreshing: false });
    }
  },

  async refresh() {
    set({ isLoading: true, authMessage: null });
    try {
      const accessToken = await get().refreshAccessToken();
      if (!accessToken) throw new Error('Unable to refresh session');

      const me = await authApi.me();
      set({ user: me.user, role: me.user.role, sessions: me.sessions, permissions: [], isAuthenticated: true });
    } finally {
      set({ isLoading: false });
    }
  },

  setUser(user: User) {
    set({ user, role: user.role, permissions: [], isAuthenticated: true });
  },

  clearAuth(message?: string | null) {
    set({
      user: null,
      role: null,
      permissions: [],
      accessToken: null,
      sessions: [],
      isAuthenticated: false,
      authMessage: typeof message === 'undefined' ? null : message,
    });
  },

  clearAuthMessage() {
    set({ authMessage: null });
  },
}));

setAuthRuntimeHooks({
  getAccessToken: () => useAuthStore.getState().accessToken,
  onRefreshToken: async () => useAuthStore.getState().refreshAccessToken(),
  onAuthInvalid: (message) => {
    useAuthStore.getState().clearAuth(message || 'Your session has expired. Please sign in again.');
    if (!window.location.pathname.startsWith('/sign-in')) {
      window.location.assign('/sign-in');
    }
  },
});
