import type { StatusTone } from "@/components/ui";
import type { ApiHealthResponse, AsyncState, ServiceHealthResponse } from "@/types";

/** Presentation model for a single service status card. */
export interface ServiceView {
  tone: StatusTone;
  label: string;
  detail: string | null;
  latencyMs: number | null;
  isLoading: boolean;
}

const LOADING: ServiceView = {
  tone: "neutral",
  label: "Checking…",
  detail: null,
  latencyMs: null,
  isLoading: true,
};

/** Map the backend liveness check to a view. */
export function apiHealthView(state: AsyncState<ApiHealthResponse>): ServiceView {
  switch (state.status) {
    case "loading":
      return LOADING;
    case "success":
      return {
        tone: "success",
        label: "Operational",
        detail: null,
        latencyMs: null,
        isLoading: false,
      };
    case "error":
      return {
        tone: "danger",
        label: "Unreachable",
        detail: state.error,
        latencyMs: null,
        isLoading: false,
      };
  }
}

/** Map a dependency (database/redis) check to a view, based only on real responses. */
export function dependencyHealthView(state: AsyncState<ServiceHealthResponse>): ServiceView {
  switch (state.status) {
    case "loading":
      return LOADING;
    case "success":
      return state.data.status === "ok"
        ? {
            tone: "success",
            label: "Operational",
            detail: null,
            latencyMs: state.data.latency_ms,
            isLoading: false,
          }
        : {
            tone: "danger",
            label: "Unavailable",
            detail: state.data.detail ?? "Service reported unavailable.",
            latencyMs: null,
            isLoading: false,
          };
    case "error":
      return {
        tone: "warning",
        label: "Unknown",
        detail: `Status could not be checked: ${state.error}.`,
        latencyMs: null,
        isLoading: false,
      };
  }
}
