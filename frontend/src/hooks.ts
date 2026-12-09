import { useCallback, useEffect, useRef, useState } from "react";

/** Load data, optionally re-polling while `shouldPoll(data)` is true. */
export function useResource<T>(
  load: () => Promise<T>,
  deps: unknown[],
  shouldPoll?: (data: T) => boolean,
  intervalMs = 1500,
) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const loadRef = useRef(load);
  loadRef.current = load;

  const refresh = useCallback(async () => {
    try {
      const d = await loadRef.current();
      setData(d);
      setError(null);
      return d;
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    setLoading(true);
    setData(null);
    const tick = async () => {
      const d = await refresh();
      if (!cancelled && d && shouldPoll?.(d)) timer = setTimeout(tick, intervalMs);
    };
    tick();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, error, loading, refresh, setData };
}
