import "server-only";
import createClient from "openapi-fetch";
import type { paths } from "./schema";

/**
 * API client for Server Components. Talks to Django over the internal Docker network
 * (API_INTERNAL_URL). Never import this from a Client Component — use `lib/api/browser.ts`.
 */
export const api = createClient<paths>({
  baseUrl: process.env.API_INTERNAL_URL ?? "http://localhost:8000",
  cache: "no-store",
});
