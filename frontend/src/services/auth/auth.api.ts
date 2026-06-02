import { AUTH_API } from './auth.constants';
import { request } from './auth.client';

import type {
  AuthResponse,
  ListSessionsResponse,
  LoginRequest,
  MeResponse,
  RegisterLearnerRequest,
  RegisterInstructorRequest,
} from './auth.types';

export const authApi = {
  async login(payload: LoginRequest): Promise<AuthResponse> {
    return request<AuthResponse>(
      AUTH_API.LOGIN,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
      { auth: false, retryOn401: false }
    );
  },

  async registerLearner(payload: RegisterLearnerRequest): Promise<AuthResponse> {
    return request<AuthResponse>(
      AUTH_API.REGISTER_LEARNER,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
      { auth: false, retryOn401: false }
    );
  },

  async registerInstructor(payload: RegisterInstructorRequest): Promise<AuthResponse> {
    return request<AuthResponse>(
      AUTH_API.REGISTER_INSTRUCTOR,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
      { auth: false, retryOn401: false }
    );
  },

  async refresh(): Promise<AuthResponse> {
    return request<AuthResponse>(AUTH_API.REFRESH, { method: 'POST' }, { auth: false, retryOn401: false });
  },

  async logout(): Promise<void> {
    return request<void>(AUTH_API.LOGOUT, { method: 'POST' }, { auth: true });
  },

  async logoutAll(): Promise<void> {
    return request<void>(AUTH_API.LOGOUT_ALL, { method: 'POST' }, { auth: true });
  },

  async verifyEmail(payload: { token: string }): Promise<AuthResponse> {
    return request<AuthResponse>(
      AUTH_API.VERIFY_EMAIL,
      { method: 'POST', body: JSON.stringify(payload) },
      { auth: false, retryOn401: false }
    );
  },

  async requestReset(payload: { email: string }): Promise<AuthResponse> {
    return request<AuthResponse>(
      AUTH_API.REQUEST_RESET,
      { method: 'POST', body: JSON.stringify(payload) },
      { auth: false, retryOn401: false }
    );
  },

  async resetPassword(payload: { token: string; new_password: string }): Promise<AuthResponse> {
    return request<AuthResponse>(
      AUTH_API.RESET_PASSWORD,
      { method: 'POST', body: JSON.stringify(payload) },
      { auth: false, retryOn401: false }
    );
  },

  async me(options?: { suppressAuthInvalid?: boolean }): Promise<MeResponse> {
    return request<MeResponse>(AUTH_API.ME, { method: 'GET' }, { auth: true, suppressAuthInvalid: options?.suppressAuthInvalid });
  },

  async getSessions(): Promise<ListSessionsResponse> {
    return request<ListSessionsResponse>(AUTH_API.SESSIONS, { method: 'GET' }, { auth: true });
  },

  async deleteSession(id: string): Promise<void> {
    return request<void>(`${AUTH_API.SESSIONS}/${encodeURIComponent(id)}`, { method: 'DELETE' }, { auth: true });
  },
};
