import { useCallback, useEffect, useRef, useState } from "react";

import { toApiError } from "@/services/apiClient";
import type { AsyncState } from "@/types";

interface Options {
  /** Re-fetch periodically (ms). Omit to fetch once. */
  pollIntervalMs?: number;
}

export interface AsyncResource<T> {
  state: AsyncState<T>;
  /** True while a background refresh is running (state keeps last result). */
  isRefreshing: boolean;
  refresh: () => void;
}

/**
 * Loads data from an async function with explicit loading/success/error states.
 * The first load shows "loading"; later refreshes keep the previous result
 * visible and expose `isRefreshing` instead.
 */
export function useAsyncResource<T>(
  fetcher: () => Promise<T>,
  { pollIntervalMs }: Options = {},
): AsyncResource<T> {
  const [state, setState] = useState<AsyncState<T>>({
    status: "loading",
    data: undefined,
    error: undefined,
  });
  const [isRefreshing, setIsRefreshing] = useState(false);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;
  const requestId = useRef(0);

  const load = useCallback(async () => {
    const id = ++requestId.current;
    setIsRefreshing(true);
    try {
      const data = await fetcherRef.current();
      if (id === requestId.current) setState({ status: "success", data, error: undefined });
    } catch (error) {
      if (id === requestId.current) {
        setState({ status: "error", data: undefined, error: toApiError(error).message });
      }
    } finally {
      if (id === requestId.current) setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load();
    if (!pollIntervalMs) return () => { requestId.current++; };
    const timer = window.setInterval(() => void load(), pollIntervalMs);
    return () => {
      window.clearInterval(timer);
      requestId.current++; // ignore in-flight responses after unmount
    };
  }, [load, pollIntervalMs]);

  return { state, isRefreshing, refresh: () => void load() };
}
