import { AUTH_API } from './auth.constants';

import type {
  LoginRequest,
  LoginResponse,
  RegisterLearnerRequest,
  RegisterInstructorRequest,
  User,
  SessionsList,
} from './auth.types';

const getBaseUrl = () => {
  const env = (import.meta.env && import.meta.env.VITE_API_BASE_URL) as string | undefined;
  return env ? env.replace(/\/$/, '') : '';
};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const base = getBaseUrl();
  const res = await fetch(base + path, {
    credentials: 'include', // allow HttpOnly refresh cookie
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });

  const text = await res.text();
  const data = text ? JSON.parse(text) : null;

  if (!res.ok) {
    const err = new Error((data && (data.message || data.error)) || res.statusText);
    // attach details
    (err as any).status = res.status;
    (err as any).data = data;
    throw err;
  }

  return data as T;
}

export const authApi = {
  async login(payload: LoginRequest): Promise<LoginResponse> {
    return request<LoginResponse>(AUTH_API.LOGIN, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async registerLearner(payload: RegisterLearnerRequest): Promise<void> {
    return request<void>(AUTH_API.REGISTER_LEARNER, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async registerInstructor(payload: RegisterInstructorRequest): Promise<void> {
    return request<void>(AUTH_API.REGISTER_INSTRUCTOR, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async refresh(): Promise<LoginResponse> {
    return request<LoginResponse>(AUTH_API.REFRESH, { method: 'POST' });
  },

  async logout(): Promise<void> {
    return request<void>(AUTH_API.LOGOUT, { method: 'POST' });
  },

  async logoutAll(): Promise<void> {
    return request<void>(AUTH_API.LOGOUT_ALL, { method: 'POST' });
  },

  async verifyEmail(payload: { token: string }): Promise<void> {
    return request<void>(AUTH_API.VERIFY_EMAIL, { method: 'POST', body: JSON.stringify(payload) });
  },

  async requestReset(payload: { email: string }): Promise<void> {
    return request<void>(AUTH_API.REQUEST_RESET, { method: 'POST', body: JSON.stringify(payload) });
  },

  async resetPassword(payload: { token: string; password: string }): Promise<void> {
    return request<void>(AUTH_API.RESET_PASSWORD, { method: 'POST', body: JSON.stringify(payload) });
  },

  async me(): Promise<User> {
    return request<User>(AUTH_API.ME, { method: 'GET' });
  },

  async getSessions(): Promise<SessionsList[]> {
    return request<SessionsList[]>(AUTH_API.SESSIONS, { method: 'GET' });
  },

  async deleteSession(id: string): Promise<void> {
    return request<void>(`${AUTH_API.SESSIONS}/${encodeURIComponent(id)}`, { method: 'DELETE' });
  },
};
