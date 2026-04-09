const csrfCookieName = process.env.NEXT_PUBLIC_CSRF_COOKIE_NAME ?? "helix_csrf_token";

export const csrfHeaderName = "x-csrf-token";

export function getBrowserCsrfToken(): string | null {
  if (typeof document === "undefined") {
    return null;
  }

  const prefix = `${csrfCookieName}=`;
  const match = document.cookie
    .split(";")
    .map((entry) => entry.trim())
    .find((entry) => entry.startsWith(prefix));

  return match ? decodeURIComponent(match.slice(prefix.length)) : null;
}
