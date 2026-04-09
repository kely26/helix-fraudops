import { ReactNode } from "react";

import type { UserProfile } from "@/types";

import { Sidebar } from "@/components/layout/sidebar";
import { Topbar } from "@/components/layout/topbar";

export function AppShell({
  children,
  currentUser
}: {
  children: ReactNode;
  currentUser?: UserProfile;
}) {
  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(52,215,195,0.18),_transparent_26%),radial-gradient(circle_at_bottom_right,_rgba(246,185,79,0.14),_transparent_24%),linear-gradient(180deg,_#06111d_0%,_#091827_48%,_#07101a_100%)] text-slate-100">
      <div className="mx-auto flex min-h-screen max-w-[1720px]">
        <Sidebar currentUser={currentUser} />
        <main className="min-w-0 flex-1 px-4 py-4 sm:px-6 lg:px-8 xl:px-10 2xl:px-12">
          <Topbar initialCurrentUser={currentUser} />
          <div className="pb-10">{children}</div>
        </main>
      </div>
    </div>
  );
}
