import { Suspense } from "react";

import { MeetingPage } from "@/components/meeting/meeting-page";

export default function Page() {
  return (
    <Suspense>
      <MeetingPage />
    </Suspense>
  );
}
