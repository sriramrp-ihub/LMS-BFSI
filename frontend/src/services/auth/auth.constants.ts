export const AUTH_API = {
  LOGIN: '/auth/login',
  REGISTER_LEARNER: '/auth/register/learner',
  REGISTER_INSTRUCTOR: '/auth/register/instructor',
  REFRESH: '/auth/refresh',
  LOGOUT: '/auth/logout',
  LOGOUT_ALL: '/auth/logout-all',
  VERIFY_EMAIL: '/auth/verify-email',
  REQUEST_RESET: '/auth/request-reset',
  RESET_PASSWORD: '/auth/reset-password',
  ME: '/auth/me',
  SESSIONS: '/auth/sessions',
};

export const STORAGE_KEYS = {
  // We intentionally do NOT store refresh tokens. Access token stored in-memory only.
  LAST_AUTH_ROLE: 'lms:last_auth_role',
};
