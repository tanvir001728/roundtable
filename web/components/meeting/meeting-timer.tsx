"use client";

import { AlarmClock } from "lucide-react";

import type { Meeting } from "@/lib/queries";
import { useNow } from "@/lib/use-now";
import { cn } from "@/lib/utils";

function clock(totalSeconds: number) {
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor(totalSeconds / 60) % 60;
  const seconds = String(totalSeconds % 60).padStart(2, "0");
  return hours ? `${hours}:${String(minutes).padStart(2, "0")}:${seconds}` : `${minutes}:${seconds}`;
}

export function MeetingTimer({ meeting, receivedAt }: { meeting: Meeting; receivedAt: number }) {
  const now = useNow(250);
  if (!meeting.section || !meeting.section_started_at) return null;

  // Server time minus the moment this state arrived, so every browser counts from the server's clock.
  const offset = Date.parse(meeting.server_time) - receivedAt;
  const elapsed = now + offset - Date.parse(meeting.section_started_at);
  const left = meeting.section_minutes[meeting.section] * 60_000 - elapsed;
  const over = left < 0;

  return (
    <div
      role="timer"
      aria-label={over ? "Over time" : "Time left in this section"}
      className={cn("flex items-baseline gap-2 font-bold tabular-nums", over && "text-red-700")}
    >
      {over && <AlarmClock className="size-6 self-center" />}
      <span className="text-4xl">
        {over ? `+${clock(Math.floor(-left / 1000))}` : clock(Math.ceil(left / 1000))}
      </span>
      <span className="text-sm font-semibold">{over ? "over" : "left"}</span>
    </div>
  );
}
