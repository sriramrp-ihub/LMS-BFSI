export type Role = string;

export interface RegisterLearnerRequest {
  email: string;
  password: string;
  device_label?: string | null;
  device_hash?: string | null;
  ip?: string | null;
  user_agent?: string | null;
}

export type RegisterInstructorRequest = RegisterLearnerRequest;

export interface LoginRequest {
  email: string;
  password: string;
  device_label?: string | null;
  device_hash?: string | null;
  ip?: string | null;
  user_agent?: string | null;
}

export interface UserRead {
  id: string;
  email: string;
  role: string;
  status: string;
  token_version: number;
  email_verified: boolean;
  created_at: string;
  updated_at: string;
  deleted_at: string | null;
  created_by: string | null;
  updated_by: string | null;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  refresh_expires_in: number;
  session_id: string;
}

export interface AuthResponse {
  user: UserRead;
  tokens: AuthTokens | null;
  verification_required: boolean;
}

export interface SessionRead {
  session_id: string;
  user_id: string;
  device_label: string | null;
  device_hash: string;
  ip: string | null;
  last_active: string;
  status: string;
  created_at: string;
  revoked_at: string | null;
}

export interface MeResponse {
  user: UserRead;
  sessions: SessionRead[];
}

export interface ListSessionsResponse {
  sessions: SessionRead[];
}

// Derived app-level aliases mapped from backend contract types.
export type User = UserRead;
