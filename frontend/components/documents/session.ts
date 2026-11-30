import "server-only";
import { cookies } from "next/headers";

/**
 * Forward the visitor's Django session cookie on server-side API calls, so that members see
 * "Interne" documents and authors their own. Django still decides what is visible.
 */
export async function sessionHeaders(): Promise<Record<string, string>> {
  const cookie = (await cookies()).toString();
  return cookie ? { cookie } : {};
}
