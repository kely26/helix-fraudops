import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { setCsrfCookie, validateMutationRequest } from "@/lib/csrf.server";

const backendBaseUrl = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000/api/v1";
const accessCookieName = process.env.SESSION_COOKIE_NAME ?? "helix_access_token";
const refreshCookieName = process.env.REFRESH_COOKIE_NAME ?? "helix_refresh_token";

async function refreshSessionTokens() {
  const store = cookies();
  const refreshToken = store.get(refreshCookieName)?.value;
  const secure = process.env.NODE_ENV === "production";

  if (!refreshToken) {
    return {
      ok: false as const,
      status: 401,
      response: NextResponse.json({ error: "Missing refresh token" }, { status: 401 })
    };
  }

  const response = await fetch(`${backendBaseUrl}/auth/refresh`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ refresh_token: refreshToken }),
    cache: "no-store"
  });

  if (!response.ok) {
    store.delete(accessCookieName);
    store.delete(refreshCookieName);
    return {
      ok: false as const,
      status: response.status,
      response: NextResponse.json({ error: "Refresh failed" }, { status: response.status })
    };
  }

  const data = await response.json();

  setCsrfCookie(secure);
  store.set(accessCookieName, data.access_token, {
    httpOnly: true,
    sameSite: "strict",
    secure,
    path: "/",
    maxAge: Number(data.access_token_expires_in_minutes ?? 15) * 60
  });
  store.set(refreshCookieName, data.refresh_token, {
    httpOnly: true,
    sameSite: "strict",
    secure,
    path: "/",
    maxAge: Number(data.refresh_token_expires_in_minutes ?? 10080) * 60
  });

  return {
    ok: true as const,
    status: 200,
    response: NextResponse.json({
      ok: true,
      role: data.role,
      roles: data.roles,
      permissions: data.permissions
    })
  };
}

export async function POST(request: NextRequest) {
  const invalidMutationResponse = validateMutationRequest(request);
  if (invalidMutationResponse) {
    return invalidMutationResponse;
  }
  const result = await refreshSessionTokens();
  return result.response;
}

export async function GET(request: NextRequest) {
  const requestedRedirect = request.nextUrl.searchParams.get("redirect_to");
  const redirectTo = requestedRedirect?.startsWith("/") ? requestedRedirect : "/";
  const result = await refreshSessionTokens();

  if (!result.ok) {
    return NextResponse.redirect(new URL("/login", request.url));
  }

  return NextResponse.redirect(new URL(redirectTo, request.url));
}
