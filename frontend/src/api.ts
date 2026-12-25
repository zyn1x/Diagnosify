import { QueryClient, useQuery } from "@tanstack/react-query";
export const cache = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 15000 } },
});
export type Session = { email: string | null; csrf: string; admin: boolean };
export type Profile = {
  name: string;
  age: number | null;
  sex: string;
  lifestyle: string;
  height_cm: number | null;
  weight_kg: number | null;
};
export type Page<T> = { results: T[]; count: number; next: string | null };
export type RecordItem = {
  id: number;
  created: string;
  status: string;
  name: string;
  notes: string;
  category: string;
  current: boolean;
};
export type Vital = {
  id: number;
  kind: string;
  value: number;
  unit: string;
  normalized: number;
  measured: string;
};
function message(value: unknown): string {
  if (typeof value === "string") return value;
  if (value && typeof value === "object")
    return Object.values(value).map(message).join(" ");
  return "Request failed.";
}
export async function api<T>(
  path: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
): Promise<T> {
  const form = body instanceof FormData;
  const token = document.cookie
    .split("; ")
    .find((x) => x.startsWith("csrftoken="))
    ?.slice(10);
  const response = await fetch("/api/v1/" + path, {
    method,
    headers: {
      ...(form ? {} : { "Content-Type": "application/json" }),
      "X-CSRFToken": token || "",
    },
    body: form ? body : JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok || !data)
    throw Error(message(data || "Service unavailable. Please retry."));
  return data as T;
}
export function useData<T>(
  path: string,
  enabled = true,
  refetchInterval?: number,
) {
  return useQuery({
    queryKey: [path],
    queryFn: () => api<T>(path),
    enabled,
    refetchInterval,
  });
}
export function save() {
  return cache.invalidateQueries();
}
