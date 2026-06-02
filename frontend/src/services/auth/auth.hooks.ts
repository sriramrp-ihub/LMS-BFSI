import { useCallback } from 'react';
import { useAuthStore } from './auth.store';
import type { User } from './auth.types';

export const useAuth = () => {
  const user = useAuthStore((s) => s.user);
  const role = useAuthStore((s) => s.role);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const isLoading = useAuthStore((s) => s.isLoading);
  const isInitializingAuth = useAuthStore((s) => s.isInitializingAuth);
  const isRefreshing = useAuthStore((s) => s.isRefreshing);
  const authMessage = useAuthStore((s) => s.authMessage);
  const hasInitializedAuth = useAuthStore((s) => s.hasInitializedAuth);

  return { user, role, isAuthenticated, isLoading, isInitializingAuth, isRefreshing, authMessage, hasInitializedAuth };
};

export const useAuthActions = () => {
  const initializeAuth = useAuthStore((s) => s.initializeAuth);
  const login = useAuthStore((s) => s.login);
  const logout = useAuthStore((s) => s.logout);
  const logoutAll = useAuthStore((s) => s.logoutAll);
  const refresh = useAuthStore((s) => s.refresh);
  const setUser = useAuthStore((s) => s.setUser);
  const clearAuth = useAuthStore((s) => s.clearAuth);
  const clearAuthMessage = useAuthStore((s) => s.clearAuthMessage);

  return {
    initializeAuth: useCallback(() => initializeAuth(), [initializeAuth]),
    login: useCallback((email: string, password: string) => login(email, password), [login]),
    logout: useCallback(() => logout(), [logout]),
    logoutAll: useCallback(() => logoutAll(), [logoutAll]),
    refresh: useCallback(() => refresh(), [refresh]),
    setUser: useCallback((u: User) => setUser(u), [setUser]),
    clearAuth: useCallback((message?: string | null) => clearAuth(message), [clearAuth]),
    clearAuthMessage: useCallback(() => clearAuthMessage(), [clearAuthMessage]),
  };
};
