import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Thin async data hook used across pages.
 * Returns { data, loading, error, refetch }.
 *
 * Constraint #7 (locked): a `cancelled` flag prevents state updates on
 * unmounted components, so navigating away during a fetch never causes a
 * stale-closure setState warning.
 */
export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const cancelledRef = useRef(false);

  const run = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const value = await fetcher();
      if (!cancelledRef.current) setData(value);
    } catch (e: unknown) {
      if (!cancelledRef.current) {
        setError(e instanceof Error ? e.message : "Unknown error");
      }
    } finally {
      if (!cancelledRef.current) setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    cancelledRef.current = false;
    run();
    return () => {
      cancelledRef.current = true;
    };
  }, [run]);

  return { data, loading, error, refetch: run } as const;
}
