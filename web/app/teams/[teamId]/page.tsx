import { Suspense } from "react";

import { TeamPage } from "@/components/team-page";

export default function Page() {
  return (
    <Suspense>
      <TeamPage />
    </Suspense>
  );
}
