"use client";

import { RouteErrorState } from "@/components/shared/route-error-state";

export default function WorkspaceError({
  error,
  reset
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <RouteErrorState
      title="Workspace request failed"
      description={error.message || "A protected workspace request did not complete successfully."}
      onRetry={reset}
    />
  );
}
