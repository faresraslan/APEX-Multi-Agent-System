import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, toApiError } from "@/services/apiClient";
import type { AsyncState } from "@/types";

interface Options {
  /** Re-fetch periodically (ms). Omit to fetch once. */
  pollIntervalMs?: number;
  /**
   * Identity of the request (e.g. serialized filters or a resource id).
   * When it changes the resource is fetched again; responses that belong to
   * an older key are ignored.
   */
  key?: string;
  /**
   * When the key changes, keep showing the previous data (with
   * `isRefreshing`) instead of returning to "loading". Useful for filtered
   * lists; leave false for single resources so stale details never show.
   */
  keepPreviousData?: boolean;
}

export interface AsyncResource<T> {
  state: AsyncState<T>;
  /** True while a background refresh is running (state keeps last result). */
  isRefreshing: boolean;
  /** The last load error with status/code (undefined after a success). */
  error: ApiError | undefined;
  refresh: () => void;
  /** Replace the loaded data locally, e.g. with the body returned by a mutation. */
  setData: (data: T) => void;
}

/**
 * Loads data from an async function with explicit loading/success/error states.
 * The first load shows "loading"; later refreshes keep the previous result
 * visible and expose `isRefreshing` instead. A key change returns to
 * "loading" unless `keepPreviousData` is set.
 */
export function useAsyncResource<T>(
  fetcher: () => Promise<T>,
  { pollIntervalMs, key, keepPreviousData = false }: Options = {},
): AsyncResource<T> {
  const [state, setState] = useState<AsyncState<T>>({
    status: "loading",
    data: undefined,
    error: undefined,
  });
  const [error, setError] = useState<ApiError | undefined>(undefined);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;
  const requestId = useRef(0);
  const loadedKey = useRef(key);

  const load = useCallback(async () => {
    const id = ++requestId.current;
    setIsRefreshing(true);
    try {
      const data = await fetcherRef.current();
      if (id === requestId.current) {
        setState({ status: "success", data, error: undefined });
        setError(undefined);
      }
    } catch (caught) {
      if (id === requestId.current) {
        const apiError = toApiError(caught);
        setState({ status: "error", data: undefined, error: apiError.message });
        setError(apiError);
      }
    } finally {
      if (id === requestId.current) setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    if (loadedKey.current !== key) {
      loadedKey.current = key;
      if (!keepPreviousData) {
        setState({ status: "loading", data: undefined, error: undefined });
        setError(undefined);
      }
    }
    void load();
    if (!pollIntervalMs) return () => { requestId.current++; };
    const timer = window.setInterval(() => void load(), pollIntervalMs);
    return () => {
      window.clearInterval(timer);
      requestId.current++; // ignore in-flight responses after unmount
    };
  }, [load, pollIntervalMs, key, keepPreviousData]);

  const refresh = useCallback(() => void load(), [load]);
  const setData = useCallback((data: T) => {
    requestId.current++; // a pending older response must not overwrite this
    setIsRefreshing(false);
    setState({ status: "success", data, error: undefined });
    setError(undefined);
  }, []);

  return { state, isRefreshing, error, refresh, setData };
}