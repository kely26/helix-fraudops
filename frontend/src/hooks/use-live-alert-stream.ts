"use client";

import { useEffect, useState } from "react";

import type { LiveAlertStreamSnapshot } from "@/types";

import { createRealtimeSessionToken } from "@/hooks/use-monitoring-data";

type LiveAlertStreamState = {
  snapshot: LiveAlertStreamSnapshot | null;
  status: "connecting" | "connected" | "reconnecting" | "disconnected";
  error: string | null;
};

function buildWebSocketUrl() {
  const configuredUrl =
    process.env.NEXT_PUBLIC_BACKEND_WS_URL ?? "ws://localhost:8000/api/v1/realtime/alerts/ws";
  return new URL(configuredUrl).toString();
}

export function useLiveAlertStream() {
  const [state, setState] = useState<LiveAlertStreamState>({
    snapshot: null,
    status: "connecting",
    error: null
  });

  useEffect(() => {
    let socket: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let cancelled = false;
    let reconnectAttempts = 0;

    async function connect() {
      if (cancelled) {
        return;
      }

      setState((current) => ({
        ...current,
        status: reconnectAttempts > 0 ? "reconnecting" : "connecting"
      }));

      try {
        const token = await createRealtimeSessionToken();
        if (cancelled) {
          return;
        }

        socket = new WebSocket(buildWebSocketUrl(), [
          "helix-live-alerts.v1",
          token.access_token
        ]);
        socket.onopen = () => {
          reconnectAttempts = 0;
          setState((current) => ({ ...current, status: "connected", error: null }));
        };
        socket.onmessage = (message) => {
          try {
            const parsed = JSON.parse(message.data) as {
              event?: string;
              payload?: LiveAlertStreamSnapshot;
            };
            const snapshot = parsed.payload ?? null;
            if (parsed.event === "alerts.snapshot" && snapshot) {
              setState((current) => ({
                ...current,
                snapshot,
                status: "connected",
                error: null
              }));
            }
          } catch (error) {
            setState((current) => ({
              ...current,
              error: error instanceof Error ? error.message : "Live stream payload parsing failed."
            }));
          }
        };
        socket.onclose = () => {
          if (cancelled) {
            return;
          }
          reconnectAttempts += 1;
          setState((current) => ({
            ...current,
            status: "reconnecting",
            error: current.error ?? "Live stream disconnected. Reconnecting..."
          }));
          reconnectTimer = setTimeout(() => {
            void connect();
          }, Math.min(10_000, 1_000 * reconnectAttempts));
        };
        socket.onerror = () => {
          setState((current) => ({
            ...current,
            error: current.error ?? "Realtime alert stream encountered an error."
          }));
        };
      } catch (error) {
        reconnectAttempts += 1;
        setState((current) => ({
          ...current,
          status: "reconnecting",
          error: error instanceof Error ? error.message : "Unable to start realtime stream."
        }));
        reconnectTimer = setTimeout(() => {
          void connect();
        }, Math.min(10_000, 1_000 * reconnectAttempts));
      }
    }

    void connect();

    return () => {
      cancelled = true;
      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
      }
      socket?.close();
    };
  }, []);

  return state;
}
