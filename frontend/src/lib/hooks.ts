import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { api } from "./api";
import type { Lookups } from "./types";

export function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

/** Countries, pack sizes and categories: reference data, cached for the session. */
export function useLookups() {
  return useQuery({ queryKey: ["lookups"], queryFn: () => api.get<Lookups>("/lookups"), staleTime: Infinity });
}

export { keepPreviousData };
