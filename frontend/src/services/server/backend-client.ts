import { redirect } from "next/navigation";

import { getAccessToken, getRefreshToken } from "@/lib/session";

const backendBaseUrl = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000/api/v1";

function buildSafeBackendError(path: string, status: number): Error {
  return new Error(`Backend request failed for ${path} with status ${status}`);
}

async function refreshServerAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();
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
    return null;
  }

  const data = await response.json();
  return (data.access_token as string | undefined) ?? null;
}

export async function backendServerGet<T>(path: string): Promise<T> {
  let token = getAccessToken();
  if (!token) {
    token = await refreshServerAccessToken();
  }
  if (!token) {
    redirect("/login");
  }

  const response = await fetch(`${backendBaseUrl}${path}`, {
    headers: {
      Authorization: `Bearer ${token}`
    },
    cache: "no-store"
  });

  if (response.status === 401) {
    const refreshedToken = await refreshServerAccessToken();
    if (!refreshedToken) {
      redirect("/login");
    }

    const retriedResponse = await fetch(`${backendBaseUrl}${path}`, {
      headers: {
        Authorization: `Bearer ${refreshedToken}`
      },
      cache: "no-store"
    });

    if (retriedResponse.status === 401) {
      redirect("/login");
    }

    if (retriedResponse.status === 403) {
      redirect("/access-denied");
    }

    if (!retriedResponse.ok) {
      throw buildSafeBackendError(path, retriedResponse.status);
    }

    return retriedResponse.json() as Promise<T>;
  }

  if (response.status === 403) {
    redirect("/access-denied");
  }

  if (!response.ok) {
    throw buildSafeBackendError(path, response.status);
  }

  return response.json() as Promise<T>;
}
