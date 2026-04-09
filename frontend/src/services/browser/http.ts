import { csrfHeaderName, getBrowserCsrfToken } from "@/lib/csrf";

type BrowserRequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  suppressUnauthorizedRedirect?: boolean;
  suppressForbiddenRedirect?: boolean;
  retryOnUnauthorized?: boolean;
};

let refreshPromise: Promise<boolean> | null = null;

async function parseErrorMessage(response: Response): Promise<string> {
  const contentType = response.headers.get("content-type") ?? "";

  if (contentType.includes("application/json")) {
    try {
      const payload = (await response.json()) as {
        error?: string | { message?: string };
      };
      if (typeof payload.error === "string") {
        return payload.error;
      }
      if (payload.error?.message) {
        return payload.error.message;
      }
    } catch {
      return `Request failed with status ${response.status}`;
    }
  }

  const text = await response.text();
  return text || `Request failed with status ${response.status}`;
}

async function refreshBrowserSession(): Promise<boolean> {
  const csrfToken = getBrowserCsrfToken();

  if (!refreshPromise) {
    refreshPromise = fetch("/api/session/refresh", {
      method: "POST",
      credentials: "include",
      cache: "no-store",
      headers: csrfToken
        ? {
            [csrfHeaderName]: csrfToken
          }
        : undefined
    })
      .then((response) => response.ok)
      .catch(() => false)
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

export async function browserRequest<T>(
  path: string,
  options: BrowserRequestOptions = {}
): Promise<T> {
  const method = options.method ?? "GET";
  const csrfToken = method === "GET" ? null : getBrowserCsrfToken();

  const response = await fetch(path, {
    method,
    cache: "no-store",
    credentials: "include",
    headers: {
      ...(options.body
        ? {
            "Content-Type": "application/json"
          }
        : {}),
      ...(csrfToken
        ? {
            [csrfHeaderName]: csrfToken
          }
        : {})
    },
    body: options.body ? JSON.stringify(options.body) : undefined
  });

  if (response.status === 401 && !options.suppressUnauthorizedRedirect) {
    if (options.retryOnUnauthorized !== false && path !== "/api/session/refresh") {
      const refreshed = await refreshBrowserSession();
      if (refreshed) {
        return browserRequest<T>(path, {
          ...options,
          retryOnUnauthorized: false
        });
      }
    }

    window.location.href = "/login";
    throw new Error("Authentication required");
  }

  if (response.status === 403 && !options.suppressForbiddenRedirect) {
    window.location.href = "/access-denied";
    throw new Error("Access denied");
  }

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }

  return response.json() as Promise<T>;
}

export function browserGet<T>(
  path: string,
  options: Omit<BrowserRequestOptions, "method" | "body"> = {}
) {
  return browserRequest<T>(path, { ...options, method: "GET" });
}

export function browserPost<T>(path: string, body: unknown, options: Omit<BrowserRequestOptions, "method" | "body"> = {}) {
  return browserRequest<T>(path, { ...options, method: "POST", body });
}

export function browserPatch<T>(path: string, body: unknown, options: Omit<BrowserRequestOptions, "method" | "body"> = {}) {
  return browserRequest<T>(path, { ...options, method: "PATCH", body });
}

export function browserPut<T>(path: string, body: unknown, options: Omit<BrowserRequestOptions, "method" | "body"> = {}) {
  return browserRequest<T>(path, { ...options, method: "PUT", body });
}

export function browserDelete<T>(path: string, options: Omit<BrowserRequestOptions, "method" | "body"> = {}) {
  return browserRequest<T>(path, { ...options, method: "DELETE" });
}
