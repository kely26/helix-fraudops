"use client";

import { RouteErrorState } from "@/components/shared/route-error-state";

export default function GlobalError({
  error,
  reset
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <RouteErrorState
      title="Application error"
      description={error.message || "An unexpected application error occurred."}
      onRetry={reset}
    />
  );
}
