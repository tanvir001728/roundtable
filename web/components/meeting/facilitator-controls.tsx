"use client";

import { ArrowRight } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { ApiError } from "@/lib/api";
import { type Meeting, useAdvanceMeeting, useEndMeeting } from "@/lib/queries";

export function FacilitatorControls({ teamId, meeting }: { teamId: string; meeting: Meeting }) {
  const advance = useAdvanceMeeting(teamId);
  const end = useEndMeeting(teamId);
  const [confirming, setConfirming] = useState(false);
  const inConclude = meeting.section === "conclude";

  function next() {
    if (!meeting.section) return;
    advance.mutate(
      { meetingId: meeting.id, from: meeting.section },
      {
        onError: (e) =>
          e instanceof ApiError && e.code === "stale_section"
            ? toast.info("The meeting had already moved on.")
            : toast.error(e.message),
      },
    );
  }

  function finish() {
    end.mutate(meeting.id, {
      onSuccess: () => setConfirming(false),
      onError: (e) => toast.error(e.message),
    });
  }

  return (
    <div className="flex items-center gap-2">
      <Popover open={confirming} onOpenChange={setConfirming}>
        <PopoverTrigger asChild>
          <Button variant={inConclude ? "default" : "outline"}>End meeting</Button>
        </PopoverTrigger>
        <PopoverContent align="end" className="w-72 p-3">
          <p className="font-medium">End the meeting for everyone?</p>
          <p className="text-xs text-muted-foreground">
            This saves the summary, and it can&apos;t be undone.
          </p>
          <div className="flex justify-end gap-2">
            <Button size="sm" variant="ghost" onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button size="sm" onClick={finish} disabled={end.isPending}>
              End meeting
            </Button>
          </div>
        </PopoverContent>
      </Popover>
      {!inConclude && (
        <Button onClick={next} disabled={advance.isPending}>
          Next section
          <ArrowRight />
        </Button>
      )}
    </div>
  );
}
