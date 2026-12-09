import axios, { AxiosError } from "axios";

/**
 * Single, centralized HTTP client for the APEX backend.
 * All feature services must use this instance instead of calling axios/fetch.
 */
export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 8000,
  headers: { Accept: "application/json" },
});

/** Error raised by service functions with a user-presentable message. */
export class ApiError extends Error {
  readonly status: number | undefined;
  readonly isNetworkError: boolean;

  constructor(message: string, options: { status?: number; isNetworkError?: boolean } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = options.status;
    this.isNetworkError = options.isNetworkError ?? false;
  }
}

interface ErrorEnvelope {
  error?: { message?: string };
}

/** Convert any thrown value into an ApiError with a safe message. */
export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ErrorEnvelope>;
    if (!axiosError.response) {
      return new ApiError("Backend unreachable", { isNetworkError: true });
    }
    const status = axiosError.response.status;
    const message = axiosError.response.data?.error?.message ?? `Request failed (HTTP ${status})`;
    return new ApiError(message, { status });
  }
  return new ApiError(error instanceof Error ? error.message : "Unexpected error");
}
