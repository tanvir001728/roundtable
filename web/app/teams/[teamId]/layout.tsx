import { Suspense } from "react";

import { AppHeader } from "@/components/app-header";

export default function TeamLayout({ children }: LayoutProps<"/teams/[teamId]">) {
  return (
    <>
      <Suspense fallback={<div className="h-[57px] border-b" />}>
        <AppHeader />
      </Suspense>
      <main className="mx-auto max-w-6xl px-4 py-6">{children}</main>
    </>
  );
}
