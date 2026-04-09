import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { clearCsrfCookie, validateMutationRequest } from "@/lib/csrf.server";

const backendBaseUrl = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000/api/v1";
const accessCookieName = process.env.SESSION_COOKIE_NAME ?? "helix_access_token";
const refreshCookieName = process.env.REFRESH_COOKIE_NAME ?? "helix_refresh_token";

export async function POST(request: NextRequest) {
  const invalidMutationResponse = validateMutationRequest(request);
  if (invalidMutationResponse) {
    return invalidMutationResponse;
  }

  const store = cookies();
  const refreshToken = store.get(refreshCookieName)?.value;

  if (refreshToken) {
    await fetch(`${backendBaseUrl}/auth/logout`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: "no-store"
    }).catch(() => null);
  }

  store.delete(accessCookieName);
  store.delete(refreshCookieName);
  clearCsrfCookie();

  return NextResponse.json({ ok: true });
}
