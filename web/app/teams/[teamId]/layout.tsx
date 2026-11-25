import { Suspense } from "react";

import { AppSidebar, SidebarFrame } from "@/components/app-sidebar";
import { LiveUpdates } from "@/components/live-updates";

export default function TeamLayout({ children }: LayoutProps<"/teams/[teamId]">) {
  return (
    <div className="lg:flex">
      <Suspense fallback={<SidebarFrame />}>
        <AppSidebar />
        <LiveUpdates />
      </Suspense>
      <main className="min-w-0 flex-1 px-4 py-6 lg:px-10 lg:py-10">
        <div className="mx-auto max-w-6xl">{children}</div>
      </main>
    </div>
  );
}
