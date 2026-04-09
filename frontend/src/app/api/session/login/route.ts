import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { setCsrfCookie, validateOriginOnlyRequest } from "@/lib/csrf.server";

const backendBaseUrl = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000/api/v1";
const accessCookieName = process.env.SESSION_COOKIE_NAME ?? "helix_access_token";
const refreshCookieName = process.env.REFRESH_COOKIE_NAME ?? "helix_refresh_token";

export async function POST(request: NextRequest) {
  const invalidOriginResponse = validateOriginOnlyRequest(request);
  if (invalidOriginResponse) {
    return invalidOriginResponse;
  }

  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid authentication request" }, { status: 400 });
  }

  const response = await fetch(`${backendBaseUrl}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload),
    cache: "no-store"
  });

  if (!response.ok) {
    return NextResponse.json({ error: "Authentication failed" }, { status: response.status });
  }

  const data = await response.json();
  const store = cookies();
  const secure = process.env.NODE_ENV === "production";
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

  return NextResponse.json({
    ok: true,
    role: data.role,
    roles: data.roles,
    permissions: data.permissions,
    full_name: data.full_name
  });
}
