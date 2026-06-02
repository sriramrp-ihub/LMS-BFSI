type RuntimeHooks = {
  getAccessToken: () => string | null;
  onRefreshToken: () => Promise<string | null>;
  onAuthInvalid: (message?: string) => void;
};

type RequestConfig = {
  auth?: boolean;
  retryOn401?: boolean;
  suppressAuthInvalid?: boolean;
};

export class ApiError extends Error {
  status: number;
  data: unknown;

  constructor(message: string, status: number, data: unknown) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

const runtimeHooks: RuntimeHooks = {
  getAccessToken: () => null,
  onRefreshToken: async () => null,
  onAuthInvalid: () => {},
};

let refreshPromise: Promise<string | null> | null = null;

const getBaseUrl = () => {
  const env = (import.meta.env && import.meta.env.VITE_API_BASE_URL) as string | undefined;
  return env ? env.replace(/\/$/, '') : '';
};

export function setAuthRuntimeHooks(hooks: Partial<RuntimeHooks>) {
  if (hooks.getAccessToken) runtimeHooks.getAccessToken = hooks.getAccessToken;
  if (hooks.onRefreshToken) runtimeHooks.onRefreshToken = hooks.onRefreshToken;
  if (hooks.onAuthInvalid) runtimeHooks.onAuthInvalid = hooks.onAuthInvalid;
}

async function parseResponse<T>(res: Response): Promise<T> {
  const text = await res.text();
  return (text ? JSON.parse(text) : null) as T;
}

export async function request<T>(path: string, options: RequestInit = {}, config: RequestConfig = {}): Promise<T> {
  const { auth = false, retryOn401 = auth, suppressAuthInvalid = false } = config;

  const headers = new Headers(options.headers || {});
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }

  if (auth) {
    const token = runtimeHooks.getAccessToken();
    if (token) headers.set('Authorization', `Bearer ${token}`);
  }

  const execute = async () =>
    fetch(getBaseUrl() + path, {
      credentials: 'include',
      ...options,
      headers,
    });

  let res = await execute();

  if (res.status === 401 && auth && retryOn401) {
    try {
      if (!refreshPromise) {
        refreshPromise = runtimeHooks.onRefreshToken().finally(() => {
          refreshPromise = null;
        });
      }

      const newToken = await refreshPromise;
      if (newToken) {
        headers.set('Authorization', `Bearer ${newToken}`);
        res = await execute();
      }
    } catch {
      if (!suppressAuthInvalid) {
        runtimeHooks.onAuthInvalid('Your session has expired. Please sign in again.');
      }
    }
  }

  const data = await parseResponse<unknown>(res);

  if (!res.ok) {
    if (res.status === 401 && auth) {
      if (!suppressAuthInvalid) {
        runtimeHooks.onAuthInvalid('Your session has expired. Please sign in again.');
      }
    }
    throw new ApiError(((data as any)?.message || (data as any)?.error || res.statusText) as string, res.status, data);
  }

  return data as T;
}
