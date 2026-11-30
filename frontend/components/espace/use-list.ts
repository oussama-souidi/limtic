"use client";
import { useCallback, useEffect, useState } from "react";
import { get, type Page } from "@/lib/api/send";

/** Paginated list state for back-office tables. Re-fetches when params change. */
export function useList<T>(path: string, params: Record<string, string | number | undefined>) {
  const [data, setData] = useState<Page<T> | null>(null);
  const [error, setError] = useState(false);
  const key = JSON.stringify(params);
  const reload = useCallback(() => {
    get<Page<T>>(path, JSON.parse(key)).then(
      (d) => { setError(false); setData(d); },
      () => setError(true),
    );
  }, [path, key]);
  useEffect(reload, [reload]);
  return { data, error, reload };
}

/** Non-paginated list (endpoints with pagination_class = None). */
export function useArray<T>(path: string) {
  const [data, setData] = useState<T[] | null>(null);
  const reload = useCallback(() => {
    get<T[]>(path).then(setData, () => setData([]));
  }, [path]);
  useEffect(reload, [reload]);
  return { data, reload };
}
