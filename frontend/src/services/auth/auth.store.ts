import create from 'zustand';
import { authApi } from './auth.api';
import type { User, Role } from './auth.types';

type AuthState = {
  user: User | null;
  role: Role | null;
  permissions: string[];
  accessToken: string | null; // stored in memory only
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  setUser: (u: User) => void;
  clearAuth: () => void;
};

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  role: null,
  permissions: [],
  accessToken: null,
  isAuthenticated: false,
  isLoading: false,

  async login(email: string, password: string) {
    set({ isLoading: true });
    try {
      const { accessToken } = await authApi.login({ email, password });
      // store access token in memory
      set({ accessToken });

      // fetch user
      const user = await authApi.me();
      set({ user, role: user.role, permissions: user.permissions || [], isAuthenticated: true });
    } finally {
      set({ isLoading: false });
    }
  },

  async logout() {
    set({ isLoading: true });
    try {
      await authApi.logout();
    } finally {
      set({ user: null, role: null, permissions: [], accessToken: null, isAuthenticated: false, isLoading: false });
    }
  },

  async refresh() {
    set({ isLoading: true });
    try {
      const { accessToken } = await authApi.refresh();
      set({ accessToken });
      const user = await authApi.me();
      set({ user, role: user.role, permissions: user.permissions || [], isAuthenticated: true });
    } finally {
      set({ isLoading: false });
    }
  },

  setUser(user: User) {
    set({ user, role: user.role, permissions: user.permissions || [], isAuthenticated: true });
  },

  clearAuth() {
    set({ user: null, role: null, permissions: [], accessToken: null, isAuthenticated: false });
  },
}));
