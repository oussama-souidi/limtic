import { NextResponse, type NextRequest } from "next/server";

/** Optimistic check only: Django enforces real permissions on every API call. */
export function proxy(request: NextRequest) {
  if (!request.cookies.has("sessionid")) {
    const url = new URL("/connexion", request.url);
    url.searchParams.set("next", request.nextUrl.pathname);
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = { matcher: ["/espace/:path*"] };
