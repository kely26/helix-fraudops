import { cookies } from "next/headers";

const ACCESS_COOKIE_NAME = process.env.SESSION_COOKIE_NAME ?? "helix_access_token";
const REFRESH_COOKIE_NAME = process.env.REFRESH_COOKIE_NAME ?? "helix_refresh_token";

export function getAccessToken(): string | null {
  return cookies().get(ACCESS_COOKIE_NAME)?.value ?? null;
}

export function getRefreshToken(): string | null {
  return cookies().get(REFRESH_COOKIE_NAME)?.value ?? null;
}

export function clearSessionCookies(): void {
  const store = cookies();
  store.delete(ACCESS_COOKIE_NAME);
  store.delete(REFRESH_COOKIE_NAME);
}

