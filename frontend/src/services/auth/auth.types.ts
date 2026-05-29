export type Role = 'learner' | 'instructor' | 'admin' | string;

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  accessToken: string;
}

export interface RegisterRequestBase {
  fullName: string;
  email: string;
  password: string;
}

export type RegisterLearnerRequest = RegisterRequestBase;
export type RegisterInstructorRequest = RegisterRequestBase;

export interface User {
  id: string;
  email: string;
  fullName?: string;
  role: Role;
  permissions?: string[];
}

export interface SessionsList {
  id: string;
  createdAt: string;
  userAgent?: string;
  ip?: string;
}
