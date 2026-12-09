import type { AxiosAdapter, AxiosResponse, InternalAxiosRequestConfig } from "axios";
import { AxiosError } from "axios";
import { afterEach, describe, expect, it } from "vitest";

import { dbDown, dbOk } from "@/test/fixtures";

import { ApiError, apiClient } from "./apiClient";
import { getDependencyHealth, getSystemInfo } from "./healthService";

const originalAdapter = apiClient.defaults.adapter;

/** Install a fake transport that answers like the backend would. */
function respondWith(status: number, data: unknown): void {
  const adapter: AxiosAdapter = async (config: InternalAxiosRequestConfig) => {
    const response: AxiosResponse = { data, status, statusText: "", headers: {}, config };
    const validate = config.validateStatus ?? ((s: number) => s >= 200 && s < 300);
    if (validate(status)) return response;
    throw new AxiosError("Request failed", "ERR_BAD_RESPONSE", config, null, response);
  };
  apiClient.defaults.adapter = adapter;
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
});

describe("healthService", () => {
  it("returns the body for a healthy dependency (HTTP 200)", async () => {
    respondWith(200, dbOk);
    await expect(getDependencyHealth("database")).resolves.toEqual(dbOk);
  });

  it("returns the real unavailable body for HTTP 503 instead of throwing", async () => {
    respondWith(503, dbDown);
    await expect(getDependencyHealth("database")).resolves.toEqual(dbDown);
  });

  it("maps network failures to a 'Backend unreachable' ApiError", async () => {
    apiClient.defaults.adapter = async (config) => {
      throw new AxiosError("Network Error", "ERR_NETWORK", config);
    };
    const error = await getSystemInfo().catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).message).toBe("Backend unreachable");
    expect((error as ApiError).isNetworkError).toBe(true);
  });

  it("uses the backend error envelope message for other HTTP errors", async () => {
    respondWith(500, { error: { code: "internal_error", message: "An unexpected error occurred." } });
    const error = await getSystemInfo().catch((e: unknown) => e);
    expect((error as ApiError).status).toBe(500);
    expect((error as ApiError).message).toBe("An unexpected error occurred.");
  });
});
