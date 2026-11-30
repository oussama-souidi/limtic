"use client";
import createClient, { type Middleware } from "openapi-fetch";
import type { paths } from "./schema";

export function readCookie(name: string) {
  return document.cookie
    .split("; ")
    .find((c) => c.startsWith(`${name}=`))
    ?.split("=")[1];
}

export async function csrfToken() {
  if (!readCookie("csrftoken")) await fetch("/api/auth/csrf/", { credentials: "same-origin" });
  return readCookie("csrftoken") ?? "";
}

/** Adds Django's CSRF token to unsafe requests (session auth, same origin via Caddy). */
const csrf: Middleware = {
  async onRequest({ request }) {
    if (["GET", "HEAD", "OPTIONS"].includes(request.method)) return request;
    request.headers.set("X-CSRFToken", await csrfToken());
    return request;
  },
};

/** API client for Client Components. Relative URLs: Caddy routes /api to Django. */
export const browserApi = createClient<paths>({ baseUrl: "", credentials: "same-origin" });
browserApi.use(csrf);
