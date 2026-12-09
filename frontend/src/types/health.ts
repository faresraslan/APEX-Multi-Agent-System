/**
 * API contracts mirrored from backend/app/schemas/*.
 * Keep these in sync with the Pydantic schemas.
 */

export type DependencyStatus = "ok" | "unavailable";
export type DependencyService = "database" | "redis";

/** GET /api/v1/health */
export interface ApiHealthResponse {
  status: "ok";
  service: "api";
  timestamp: string;
}

/** GET /api/v1/health/database and /api/v1/health/redis (HTTP 200 or 503). */
export interface ServiceHealthResponse {
  service: DependencyService;
  status: DependencyStatus;
  latency_ms: number | null;
  detail: string | null;
  timestamp: string;
}

/** GET /api/v1/system/info */
export interface SystemInfoResponse {
  name: string;
  full_name: string;
  version: string;
  environment: string;
  api_version: string;
  stage: string;
}
