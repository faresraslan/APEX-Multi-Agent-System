import type {
  ApiHealthResponse,
  DependencyService,
  ServiceHealthResponse,
  SystemInfoResponse,
} from "@/types";

import { apiClient, toApiError } from "./apiClient";

/** Liveness of the API process. */
export async function getApiHealth(): Promise<ApiHealthResponse> {
  try {
    const { data } = await apiClient.get<ApiHealthResponse>("/health");
    return data;
  } catch (error) {
    throw toApiError(error);
  }
}

/**
 * Live dependency check. The backend answers 503 with a valid body when the
 * dependency is down, so 503 is treated as a successful *response* carrying
 * the real "unavailable" state.
 */
export async function getDependencyHealth(
  service: DependencyService,
): Promise<ServiceHealthResponse> {
  try {
    const { data } = await apiClient.get<ServiceHealthResponse>(`/health/${service}`, {
      validateStatus: (status) => status === 200 || status === 503,
    });
    return data;
  } catch (error) {
    throw toApiError(error);
  }
}

export async function getSystemInfo(): Promise<SystemInfoResponse> {
  try {
    const { data } = await apiClient.get<SystemInfoResponse>("/system/info");
    return data;
  } catch (error) {
    throw toApiError(error);
  }
}

export const healthService = {
  getApiHealth,
  getDatabaseHealth: () => getDependencyHealth("database"),
  getRedisHealth: () => getDependencyHealth("redis"),
  getSystemInfo,
};
