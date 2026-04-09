import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { setCsrfCookie, validateMutationRequest } from "@/lib/csrf.server";

const backendBaseUrl = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000/api/v1";
const accessCookieName = process.env.SESSION_COOKIE_NAME ?? "helix_access_token";
const refreshCookieName = process.env.REFRESH_COOKIE_NAME ?? "helix_refresh_token";
const allowedTopLevelPaths = new Set([
  "accounts",
  "admin",
  "alerts",
  "audit-logs",
  "auth",
  "cases",
  "customers",
  "fraud",
  "health",
  "reports",
  "transactions"
]);

export const dynamic = "force-dynamic";

async function refreshAccessToken(): Promise<string | null> {
  const store = cookies();
  const refreshToken = store.get(refreshCookieName)?.value;
  const secure = process.env.NODE_ENV === "production";

  if (!refreshToken) {
    return null;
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
    return null;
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

  return data.access_token as string;
}

async function forwardToBackend(
  targetUrl: string,
  accessToken: string,
  method: string,
  contentType: string | null,
  requestBody: string | undefined
) {
  const forwardedHeaders: Record<string, string> = {
    Authorization: `Bearer ${accessToken}`
  };
  if (contentType) {
    forwardedHeaders["Content-Type"] = contentType;
  }

  return fetch(targetUrl, {
    method,
    headers: forwardedHeaders,
    cache: "no-store",
    body: requestBody && requestBody.length > 0 ? requestBody : undefined
  });
}

function isSafeProxyPath(pathSegments: string[]): boolean {
  if (pathSegments.length === 0) {
    return false;
  }

  if (!allowedTopLevelPaths.has(pathSegments[0])) {
    return false;
  }

  return pathSegments.every(
    (segment) => segment.length > 0 && /^[A-Za-z0-9._~-]+$/.test(segment)
  );
}

async function proxyRequest(request: NextRequest, context: { params: { path: string[] } }) {
  if (request.method !== "GET") {
    const invalidMutationResponse = validateMutationRequest(request);
    if (invalidMutationResponse) {
      return invalidMutationResponse;
    }
  }

  const store = cookies();
  let token: string | null | undefined = store.get(accessCookieName)?.value;
  if (!token) {
    token = await refreshAccessToken();
  }
  if (!token) {
    return NextResponse.json({ error: "Authentication required" }, { status: 401 });
  }

  const pathSegments = context.params.path;
  if (!isSafeProxyPath(pathSegments)) {
    return NextResponse.json({ error: "Invalid monitoring API path" }, { status: 400 });
  }

  const path = pathSegments.join("/");
  const queryString = request.nextUrl.searchParams.toString();
  const targetUrl = `${backendBaseUrl}/${path}${queryString ? `?${queryString}` : ""}`;
  const contentType = request.headers.get("content-type");
  const requestBody = request.method === "GET" || request.method === "DELETE" ? undefined : await request.text();

  let response = await forwardToBackend(
    targetUrl,
    token,
    request.method,
    contentType,
    requestBody
  );

  if (response.status === 401) {
    const refreshedToken = await refreshAccessToken();
    if (!refreshedToken) {
      return NextResponse.json({ error: "Authentication required" }, { status: 401 });
    }
    response = await forwardToBackend(
      targetUrl,
      refreshedToken,
      request.method,
      contentType,
      requestBody
    );
  }

  const body = await response.text();
  if (response.status >= 500) {
    return NextResponse.json({ error: "Upstream service unavailable" }, { status: response.status });
  }
  const proxiedHeaders = new Headers();
  const responseContentType = response.headers.get("Content-Type");
  const contentDisposition = response.headers.get("Content-Disposition");
  const cacheControl = response.headers.get("Cache-Control");

  if (responseContentType) {
    proxiedHeaders.set("Content-Type", responseContentType);
  }
  if (contentDisposition) {
    proxiedHeaders.set("Content-Disposition", contentDisposition);
  }
  if (cacheControl) {
    proxiedHeaders.set("Cache-Control", cacheControl);
  }

  return new NextResponse(body, {
    status: response.status,
    headers: proxiedHeaders
  });
}

export async function GET(request: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(request, context);
}

export async function POST(request: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(request, context);
}

export async function PATCH(request: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(request, context);
}

export async function PUT(request: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(request, context);
}

export async function DELETE(request: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(request, context);
}
