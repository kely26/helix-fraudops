import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const accessCookieName = process.env.SESSION_COOKIE_NAME ?? "helix_access_token";
const refreshCookieName = process.env.REFRESH_COOKIE_NAME ?? "helix_refresh_token";

const publicPaths = [
  "/login",
  "/access-denied",
  "/api/session/login",
  "/api/session/logout",
  "/api/session/refresh"
];

function decodeJwtExpiry(token: string): number | null {
  try {
    const parts = token.split(".");
    if (parts.length < 2) {
      return null;
    }

    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64.padEnd(Math.ceil(base64.length / 4) * 4, "=");
    const payload = JSON.parse(atob(padded)) as { exp?: number };
    return typeof payload.exp === "number" ? payload.exp : null;
  } catch {
    return null;
  }
}

function buildRefreshRedirect(request: NextRequest) {
  const refreshUrl = new URL("/api/session/refresh", request.url);
  refreshUrl.searchParams.set(
    "redirect_to",
    `${request.nextUrl.pathname}${request.nextUrl.search}`
  );
  return NextResponse.redirect(refreshUrl);
}

export function middleware(request: NextRequest) {
  const pathname = request.nextUrl.pathname;
  const isPublic = publicPaths.some((path) => pathname.startsWith(path));
  const accessToken = request.cookies.get(accessCookieName)?.value;
  const refreshToken = request.cookies.get(refreshCookieName)?.value;
  const nowInSeconds = Math.floor(Date.now() / 1000);
  const tokenExpiry = accessToken ? decodeJwtExpiry(accessToken) : null;
  const hasInvalidToken = Boolean(accessToken) && tokenExpiry === null;
  const isExpiredOrExpiring =
    hasInvalidToken || (tokenExpiry !== null ? tokenExpiry <= nowInSeconds + 30 : false);

  if (!isPublic) {
    if (!accessToken && refreshToken) {
      return buildRefreshRedirect(request);
    }

    if ((!accessToken || isExpiredOrExpiring) && !refreshToken) {
      return NextResponse.redirect(new URL("/login", request.url));
    }

    if (isExpiredOrExpiring && refreshToken) {
      return buildRefreshRedirect(request);
    }
  }

  if (accessToken && !isExpiredOrExpiring && pathname === "/login") {
    return NextResponse.redirect(new URL("/", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"]
};
