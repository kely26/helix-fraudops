import { randomUUID } from "node:crypto";

import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { csrfHeaderName } from "@/lib/csrf";

const csrfCookieName = process.env.CSRF_COOKIE_NAME ?? "helix_csrf_token";

function normalizedOrigin(value: string | null): string | null {
  if (!value) {
    return null;
  }
  try {
    return new URL(value).origin;
  } catch {
    return null;
  }
}

function allowedOrigins(request: NextRequest): Set<string> {
  const candidates = [
    request.nextUrl.origin,
    process.env.FRONTEND_BASE_URL,
    "http://127.0.0.1:3410",
    "http://localhost:3410",
  ];

  return new Set(
    candidates
      .map((value) => normalizedOrigin(value ?? null))
      .filter((value): value is string => Boolean(value)),
  );
}

export function setCsrfCookie(secure: boolean): string {
  const token = randomUUID();
  cookies().set(csrfCookieName, token, {
    httpOnly: false,
    sameSite: "strict",
    secure,
    path: "/",
  });
  return token;
}

export function clearCsrfCookie(): void {
  cookies().delete(csrfCookieName);
}

function isSameOriginRequest(request: NextRequest): boolean {
  const origin = normalizedOrigin(request.headers.get("origin"));
  if (!origin) {
    return false;
  }

  return allowedOrigins(request).has(origin);
}

export function validateMutationRequest(request: NextRequest): NextResponse | null {
  if (!isSameOriginRequest(request)) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }

  const cookieToken = cookies().get(csrfCookieName)?.value;
  const headerToken = request.headers.get(csrfHeaderName);

  if (!cookieToken || !headerToken || cookieToken !== headerToken) {
    return NextResponse.json({ error: "Invalid CSRF token" }, { status: 403 });
  }

  return null;
}

export function validateOriginOnlyRequest(request: NextRequest): NextResponse | null {
  if (!isSameOriginRequest(request)) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }
  return null;
}
