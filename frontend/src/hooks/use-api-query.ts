"use client";

import { useEffect, useState } from "react";

type UseApiQueryOptions<T> = {
  initialData?: T;
  enabled?: boolean;
  keepPreviousData?: boolean;
};

export function useApiQuery<T>(
  queryKey: string,
  fetcher: () => Promise<T>,
  options: UseApiQueryOptions<T> = {}
) {
  const [data, setData] = useState<T | undefined>(options.initialData);
  const [isLoading, setIsLoading] = useState(
    options.enabled === false ? false : options.initialData === undefined
  );
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const enabled = options.enabled ?? true;

    if (!enabled) {
      setIsLoading(false);
      if (options.keepPreviousData === false) {
        setData(options.initialData);
      }
      return () => {
        cancelled = true;
      };
    }

    async function load() {
      if (options.keepPreviousData === false) {
        setData(options.initialData);
      }
      setIsLoading(data === undefined || options.keepPreviousData === false);
      setError(null);
      try {
        const result = await fetcher();
        if (!cancelled) {
          setData(result);
        }
      } catch (caughtError) {
        if (!cancelled) {
          setError(caughtError instanceof Error ? caughtError.message : "Request failed");
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void load();

    return () => {
      cancelled = true;
    };
  }, [queryKey, options.enabled, options.keepPreviousData]);

  async function refresh() {
    if (options.enabled === false) {
      return data;
    }
    setIsLoading(true);
    setIsRefreshing(true);
    setError(null);
    try {
      const result = await fetcher();
      setData(result);
      return result;
    } catch (caughtError) {
      const message = caughtError instanceof Error ? caughtError.message : "Request failed";
      setError(message);
      throw caughtError;
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }

  return {
    data,
    isLoading,
    isRefreshing,
    error,
    refresh
  };
}
