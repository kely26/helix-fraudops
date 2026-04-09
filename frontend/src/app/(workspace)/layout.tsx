import { ReactNode } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { getServerCurrentUser } from "@/services/server/monitoring-service";

export default async function WorkspaceLayout({ children }: { children: ReactNode }) {
  const currentUser = await getServerCurrentUser();

  return <AppShell currentUser={currentUser}>{children}</AppShell>;
}
