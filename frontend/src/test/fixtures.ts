import type { ApiHealthResponse, ServiceHealthResponse, SystemInfoResponse } from "@/types";

const timestamp = "2026-01-01T00:00:00Z";

export const apiOk: ApiHealthResponse = { status: "ok", service: "api", timestamp };

export const dbOk: ServiceHealthResponse = {
  service: "database", status: "ok", latency_ms: 4.2, detail: null, timestamp,
};
export const dbDown: ServiceHealthResponse = {
  service: "database",
  status: "unavailable",
  latency_ms: null,
  detail: "Database connection failed (OperationalError).",
  timestamp,
};
export const redisOk: ServiceHealthResponse = {
  service: "redis", status: "ok", latency_ms: 1.1, detail: null, timestamp,
};
export const redisDown: ServiceHealthResponse = {
  service: "redis",
  status: "unavailable",
  latency_ms: null,
  detail: "Redis connection failed (ConnectionError).",
  timestamp,
};

export const systemInfo: SystemInfoResponse = {
  name: "APEX",
  full_name: "Multi-Agent AI Software Development System",
  version: "0.1.0",
  environment: "test",
  api_version: "v1",
  stage: "foundation",
};
