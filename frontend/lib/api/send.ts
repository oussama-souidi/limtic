"use client";
import { csrfToken } from "./browser";

/** DRF error body: `{field: [msg]}`, `{detail: msg}` or `{non_field_errors: [msg]}`. */
export type FieldErrors = Record<string, string>;

export type SendResult<T> = { ok: true; data: T } | { ok: false; errors: FieldErrors; status: number };

function flatten(body: unknown, prefix = ""): FieldErrors {
  const out: FieldErrors = {};
  if (Array.isArray(body)) {
    const strings = body.filter((x) => typeof x === "string");
    if (strings.length) out[prefix || "detail"] = strings.join(" ");
    body.forEach((x, i) => typeof x === "object" && x && Object.assign(out, flatten(x, `${prefix}.${i}`)));
  } else if (body && typeof body === "object") {
    for (const [k, v] of Object.entries(body)) {
      const key = k === "non_field_errors" ? "detail" : prefix ? `${prefix}.${k}` : k;
      if (typeof v === "string") out[key] = v;
      else Object.assign(out, flatten(v, key));
    }
  }
  return out;
}

/**
 * Write helper for back-office forms (JSON or multipart). Untyped on purpose: forms build their
 * payload from inputs; responses are typed by the caller.
 */
export async function send<T = unknown>(
  path: string,
  method: "POST" | "PATCH" | "PUT" | "DELETE",
  body?: Record<string, unknown> | FormData,
): Promise<SendResult<T>> {
  const isForm = body instanceof FormData;
  const res = await fetch(path, {
    method,
    credentials: "same-origin",
    headers: {
      "X-CSRFToken": await csrfToken(),
      ...(body && !isForm ? { "Content-Type": "application/json" } : {}),
    },
    body: isForm ? body : body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  const json = text ? JSON.parse(text) : undefined;
  if (res.ok) return { ok: true, data: json as T };
  return { ok: false, status: res.status, errors: flatten(json ?? { detail: res.statusText }) };
}

/** GET helper for back-office lists (same-origin, session cookie). */
export async function get<T>(path: string, params?: Record<string, string | number | undefined>) {
  const q = new URLSearchParams(
    Object.entries(params ?? {}).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  );
  const res = await fetch(q.size ? `${path}?${q}` : path, { credentials: "same-origin" });
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return (await res.json()) as T;
}

export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };

/** Fetch every page of a paginated endpoint (small referential lists: members, venues…). */
export async function getAll<T>(path: string, params?: Record<string, string>) {
  const out: T[] = [];
  for (let page = 1; ; page++) {
    const data = await get<Page<T>>(path, { ...params, page, page_size: 100 });
    out.push(...data.results);
    if (!data.next) return out;
  }
}
