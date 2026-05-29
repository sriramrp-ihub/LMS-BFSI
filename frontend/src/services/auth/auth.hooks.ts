import { useCallback } from 'react';
import { useAuthStore } from './auth.store';
import type { User } from './auth.types';

export const useAuth = () => {
  const user = useAuthStore((s) => s.user);
  const role = useAuthStore((s) => s.role);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const isLoading = useAuthStore((s) => s.isLoading);

  return { user, role, isAuthenticated, isLoading };
};

export const useAuthActions = () => {
  const login = useAuthStore((s) => s.login);
  const logout = useAuthStore((s) => s.logout);
  const refresh = useAuthStore((s) => s.refresh);
  const setUser = useAuthStore((s) => s.setUser);
  const clearAuth = useAuthStore((s) => s.clearAuth);

  return {
    login: useCallback((email: string, password: string) => login(email, password), [login]),
    logout: useCallback(() => logout(), [logout]),
    refresh: useCallback(() => refresh(), [refresh]),
    setUser: useCallback((u: User) => setUser(u), [setUser]),
    clearAuth: useCallback(() => clearAuth(), [clearAuth]),
  };
};
