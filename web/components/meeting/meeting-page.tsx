"use client";

import { CalendarClock } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";

import { IssuesAndTodos } from "@/components/issues-and-todos";
import { ScorecardSection } from "@/components/scorecard/scorecard-section";
import { TodosSection } from "@/components/todos/todos-section";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  type Meeting,
  useActiveMeeting,
  useJoinMeeting,
  useMe,
  useStartMeeting,
  useTeam,
} from "@/lib/queries";

import { Agenda } from "./agenda";
import { Attendees } from "./attendees";
import { FacilitatorControls } from "./facilitator-controls";
import { MeetingTimer } from "./meeting-timer";

export function MeetingPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const team = useTeam(teamId);
  const active = useActiveMeeting(teamId);
  const [ended, setEnded] = useState<Meeting | null>(null);

  const live = active.data && !active.data.ended_at ? active.data : null;
  if (active.data?.ended_at && active.data.id !== ended?.id) setEnded(active.data);
  const finished = ended?.team_id === teamId ? ended : null;

  if (team.isError) {
    return <p className="text-muted-foreground">This team doesn&apos;t exist, or you can&apos;t open it.</p>;
  }
  if (!team.data || active.isPending)
    return <Skeleton aria-label="Loading the meeting" className="h-40 w-full" />;

  const canWrite = team.data.can_write;
  if (live) {
    return (
      <LiveMeeting
        teamId={teamId}
        teamName={team.data.name}
        meeting={live}
        receivedAt={active.dataUpdatedAt}
        canWrite={canWrite}
      />
    );
  }
  if (finished) return <MeetingEnded teamId={teamId} meeting={finished} />;
  return <NoMeeting teamId={teamId} teamName={team.data.name} canWrite={canWrite} />;
}

type LiveProps = {
  teamId: string;
  teamName: string;
  meeting: Meeting;
  receivedAt: number;
  canWrite: boolean;
};

function LiveMeeting({ teamId, teamName, meeting, receivedAt, canWrite }: LiveProps) {
  const me = useMe().data;
  const join = useJoinMeeting(teamId);
  const joined = meeting.attendees.some((person) => person.id === me?.id);
  const facilitating = me?.id === meeting.facilitator.id;

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardContent className="flex flex-col gap-4">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex flex-col gap-1">
              <h1 className="text-3xl font-bold tracking-tight">{teamName} meeting</h1>
              <p className="text-sm text-muted-foreground">Facilitated by {meeting.facilitator.name}</p>
            </div>
            <MeetingTimer meeting={meeting} receivedAt={receivedAt} />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Agenda meeting={meeting} />
            {facilitating && <FacilitatorControls teamId={teamId} meeting={meeting} />}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-4">
            <Attendees meeting={meeting} />
            {!joined && (
              <div className="flex items-center gap-3">
                <p className="text-sm text-muted-foreground">Join to be counted as an attendee.</p>
                <Button
                  disabled={join.isPending}
                  onClick={() => join.mutate(meeting.id, { onError: (e) => toast.error(e.message) })}
                >
                  Join meeting
                </Button>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
      {meeting.section === "scorecard" && <ScorecardSection teamId={teamId} canWrite={canWrite} inMeeting />}
      {meeting.section === "ids" && <IssuesAndTodos teamId={teamId} canWrite={canWrite} />}
      {meeting.section === "conclude" && <TodosSection teamId={teamId} canWrite={canWrite} />}
    </div>
  );
}

function NoMeeting({ teamId, teamName, canWrite }: { teamId: string; teamName: string; canWrite: boolean }) {
  const start = useStartMeeting(teamId);
  return (
    <Card>
      <CardContent className="flex flex-col items-start gap-3 py-6">
        <CalendarClock className="size-8 text-muted-foreground" />
        <h1 className="text-2xl font-bold tracking-tight">No {teamName} meeting is running</h1>
        <p className="text-muted-foreground">
          {canWrite
            ? "Starting one makes you the facilitator. The team can join from their own browsers."
            : "When someone starts the meeting, you can join it here."}
        </p>
        {canWrite && (
          <Button
            disabled={start.isPending}
            onClick={() => start.mutate(undefined, { onError: (e) => toast.error(e.message) })}
          >
            Start meeting
          </Button>
        )}
      </CardContent>
    </Card>
  );
}

function MeetingEnded({ teamId, meeting }: { teamId: string; meeting: Meeting }) {
  return (
    <Card>
      <CardContent className="flex flex-col items-start gap-3 py-6">
        <h1 className="text-2xl font-bold tracking-tight">The meeting has ended</h1>
        <p className="text-muted-foreground">Facilitated by {meeting.facilitator.name}.</p>
        <Button variant="outline" asChild>
          <Link href={`/teams/${teamId}`}>Back to the Team page</Link>
        </Button>
      </CardContent>
    </Card>
  );
}
