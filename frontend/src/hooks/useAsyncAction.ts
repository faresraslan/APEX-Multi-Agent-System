import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, toApiError } from "@/services/apiClient";

export interface AsyncAction<Args extends unknown[], Result> {
  /**
   * Run the action. Resolves with the result, or rejects with an ApiError
   * (which is also stored in `error`) so callers can branch on failure.
   */
  run: (...args: Args) => Promise<Result>;
  isPending: boolean;
  error: ApiError | undefined;
  /** Clear a previous error (e.g. when a dialog is closed). */
  reset: () => void;
}

/**
 * Tracks one mutation (create, update, archive, delete, ...): pending flag and
 * last error. Concurrent calls are allowed; `isPending` stays true until the
 * latest call settles. State is not updated after the component unmounts.
 */
export function useAsyncAction<Args extends unknown[], Result>(
  action: (...args: Args) => Promise<Result>,
): AsyncAction<Args, Result> {
  const [isPending, setIsPending] = useState(false);
  const [error, setError] = useState<ApiError | undefined>(undefined);
  const actionRef = useRef(action);
  actionRef.current = action;
  const callId = useRef(0);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const run = useCallback(async (...args: Args): Promise<Result> => {
    const id = ++callId.current;
    setIsPending(true);
    setError(undefined);
    try {
      return await actionRef.current(...args);
    } catch (caught) {
      const apiError = toApiError(caught);
      if (mounted.current && id === callId.current) setError(apiError);
      throw apiError;
    } finally {
      if (mounted.current && id === callId.current) setIsPending(false);
    }
  }, []);

  const reset = useCallback(() => setError(undefined), []);

  return { run, isPending, error, reset };
}