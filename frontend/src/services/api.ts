import type { ApiErrorPayload, AuthResponse } from "@/types/auth";

const API_BASE_URL =
  import.meta.env.VITE_API_URL?.replace(/\/$/, "") ||
  "http://localhost:8020/api/v1";

export class ApiClientError extends Error {
  status: number;
  code: string;
  details?: Array<{ field: string; message: string }> | null;

  constructor(
    message: string,
    status: number,
    code = "API_ERROR",
    details?: Array<{ field: string; message: string }> | null
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

let accessTokenMemory: string | null = null;
let refreshPromise: Promise<AuthResponse | null> | null = null;
let onAuthFailureCallback: (() => void) | null = null;

export function setAccessToken(token: string | null): void {
  accessTokenMemory = token;
}

export function getAccessToken(): string | null {
  return accessTokenMemory;
}

export function registerAuthFailureHandler(handler: () => void): void {
  onAuthFailureCallback = handler;
}

async function parseError(response: Response): Promise<ApiClientError> {
  try {
    const data = (await response.json()) as ApiErrorPayload;
    if (data?.error?.message) {
      return new ApiClientError(
        data.error.message,
        response.status,
        data.error.code || "API_ERROR",
        data.error.details
      );
    }
  } catch {
    // fallback para erro sem corpo JSON
  }
  return new ApiClientError(
    "Não foi possível concluir a solicitação. Verifique sua conexão e tente novamente.",
    response.status
  );
}

export async function refreshSessionRequest(): Promise<AuthResponse | null> {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
        });
        if (!response.ok) {
          accessTokenMemory = null;
          return null;
        }
        const data = (await response.json()) as AuthResponse;
        accessTokenMemory = data.token.access_token;
        return data;
      } catch {
        accessTokenMemory = null;
        return null;
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

interface RequestOptions extends RequestInit {
  skipAuthRefresh?: boolean;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { skipAuthRefresh = false, headers, ...rest } = options;
  const requestHeaders = new Headers(headers);

  if (!requestHeaders.has("Content-Type") && !(rest.body instanceof FormData)) {
    requestHeaders.set("Content-Type", "application/json");
  }
  if (accessTokenMemory && !requestHeaders.has("Authorization")) {
    requestHeaders.set("Authorization", `Bearer ${accessTokenMemory}`);
  }

  const execute = () =>
    fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      credentials: "include",
      headers: requestHeaders,
    });

  let response = await execute();

  if (response.status === 401 && !skipAuthRefresh) {
    const refreshed = await refreshSessionRequest();
    if (refreshed?.token.access_token) {
      requestHeaders.set("Authorization", `Bearer ${refreshed.token.access_token}`);
      response = await execute();
    } else if (onAuthFailureCallback) {
      onAuthFailureCallback();
    }
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}
