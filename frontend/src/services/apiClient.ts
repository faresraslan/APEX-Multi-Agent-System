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
  // FastAPI expects repeated keys for list parameters: ?status=A&status=B
  // (axios' default would send status[]=A&status[]=B).
  paramsSerializer: { indexes: null },
});

/** One entry of a 422 `validation_error` response (FastAPI / Pydantic format). */
export interface ApiValidationIssue {
  type: string;
  loc: (string | number)[];
  msg: string;
}

interface ApiErrorOptions {
  status?: number;
  isNetworkError?: boolean;
  code?: string;
  details?: unknown;
}

/** Error raised by service functions with a user-presentable message. */
export class ApiError extends Error {
  readonly status: number | undefined;
  readonly isNetworkError: boolean;
  /** Machine-readable backend code, e.g. "project_archived" or "validation_error". */
  readonly code: string | undefined;
  /** Raw `error.details` from the backend envelope (shape depends on `code`). */
  readonly details: unknown;

  constructor(message: string, options: ApiErrorOptions = {}) {
    super(message);
    this.name = "ApiError";
    this.status = options.status;
    this.isNetworkError = options.isNetworkError ?? false;
    this.code = options.code;
    this.details = options.details;
  }

  get isNotFound(): boolean {
    return this.status === 404;
  }

  get isConflict(): boolean {
    return this.status === 409;
  }

  get isValidationError(): boolean {
    return this.status === 422;
  }
}

interface ErrorEnvelope {
  error?: { code?: string; message?: string; details?: unknown };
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
    const envelope = axiosError.response.data?.error;
    const message = envelope?.message ?? `Request failed (HTTP ${status})`;
    return new ApiError(message, { status, code: envelope?.code, details: envelope?.details });
  }
  return new ApiError(error instanceof Error ? error.message : "Unexpected error");
}

function isValidationIssue(value: unknown): value is ApiValidationIssue {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as Partial<ApiValidationIssue>;
  return Array.isArray(candidate.loc) && typeof candidate.msg === "string";
}

/** Pydantic prefixes custom validator messages with "Value error, ". */
function cleanMessage(message: string): string {
  return message.replace(/^Value error, /, "");
}

export interface ValidationErrors {
  /** Messages keyed by request-body field name (first message per field). */
  fields: Record<string, string>;
  /** Messages that are not tied to a single field (e.g. "At least one field..."). */
  general: string[];
}

/**
 * Extract per-field messages from a 422 `validation_error` so forms can show
 * backend validation next to the matching input. Non-validation errors
 * return empty results.
 */
export function getValidationErrors(error: ApiError | undefined): ValidationErrors {
  const result: ValidationErrors = { fields: {}, general: [] };
  if (!error || error.code !== "validation_error" || !Array.isArray(error.details)) return result;
  for (const issue of error.details) {
    if (!isValidationIssue(issue)) continue;
    const [source, field] = issue.loc;
    const message = cleanMessage(issue.msg);
    if (source === "body" && typeof field === "string") {
      result.fields[field] ??= message;
    } else {
      result.general.push(message);
    }
  }
  return result;
}