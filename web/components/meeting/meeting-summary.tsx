"use client";

import { CircleCheck, CircleDashed, TriangleAlert } from "lucide-react";
import Link from "next/link";

import { ListSkeleton } from "@/components/list-skeleton";
import { STATUS_STYLES } from "@/components/scorecard/score-cell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { localDay, shortDate } from "@/lib/format";
import { type Meeting, useIssues, useMeetingSummary, useScorecard, useTodos } from "@/lib/queries";
import { cn } from "@/lib/utils";

const STATUS = {
  on_track: { label: "On track", icon: CircleCheck },
  off_track: { label: "Off track", icon: TriangleAlert },
  pending: { label: "No score", icon: CircleDashed },
} as const;

function duration(meeting: Meeting) {
  const minutes = Math.round(
    (Date.parse(meeting.ended_at ?? meeting.server_time) - Date.parse(meeting.started_at)) / 60_000,
  );
  return minutes < 60 ? `${minutes} min` : `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
}

export function MeetingSummaryView({
  teamId,
  teamName,
  meeting,
}: {
  teamId: string;
  teamName: string;
  meeting: Meeting;
}) {
  const summary = useMeetingSummary(teamId, meeting.id);
  const measurables = useScorecard(teamId).data?.measurables ?? [];
  const solved = useIssues(teamId, "solved").data ?? [];
  const todos = useTodos(teamId).data?.todos ?? [];
  const names = new Map(meeting.attendees.map((person) => [person.id, person.name]));

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex flex-col gap-1">
          <h1 className="text-3xl font-bold tracking-tight">Meeting summary</h1>
          <p className="text-sm text-muted-foreground">
            {teamName} · {localDay(meeting.started_at)} · facilitated by {meeting.facilitator.name}
          </p>
        </div>
        <Button variant="outline" asChild>
          <Link href={`/teams/${teamId}`}>Back to the Team page</Link>
        </Button>
      </div>
      {!summary.data ? (
        summary.isError ? (
          <p className="text-destructive">Couldn&apos;t load the summary. Try refreshing.</p>
        ) : (
          <ListSkeleton label="Loading the summary" />
        )
      ) : (
        <>
          <dl className="grid grid-cols-3 gap-3">
            <Stat label="Length" value={duration(meeting)} />
            <Stat
              label="Average rating"
              value={summary.data.rating === null ? "Not rated" : summary.data.rating.toFixed(1)}
            />
            <Stat label="Attendees" value={String(summary.data.attendee_ids.length)} />
          </dl>
          <div className="grid items-start gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Scorecard, week of {shortDate(summary.data.scorecard_week)}</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="divide-y">
                  {Object.entries(summary.data.measurable_status).map(([id, status]) => {
                    const { label, icon: Icon } = STATUS[status];
                    return (
                      <li key={id} className="flex items-center justify-between gap-3 py-1.5 text-sm">
                        <span>{measurables.find((measurable) => measurable.id === id)?.name ?? id}</span>
                        <span
                          className={cn(
                            "inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-medium",
                            STATUS_STYLES[status],
                          )}
                        >
                          <Icon className="size-3.5" />
                          {label}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Decided in this meeting</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-5">
                <SummaryList
                  title={`Issues solved (${summary.data.issues_solved.length})`}
                  empty="No Issues were solved."
                >
                  {summary.data.issues_solved.map((id) => (
                    <li key={id} className="py-1.5">
                      {solved.find((issue) => issue.id === id)?.title ?? id}
                    </li>
                  ))}
                </SummaryList>
                <SummaryList
                  title={`To-Dos created (${summary.data.todos_created.length})`}
                  empty="No To-Dos were created."
                >
                  {summary.data.todos_created.map((id) => {
                    const todo = todos.find((item) => item.id === id);
                    return (
                      <li key={id} className="py-1.5 leading-6">
                        <span className="mr-2">{todo?.title ?? id}</span>
                        {todo && <span className="text-xs text-muted-foreground">{todo.owner.name}</span>}
                      </li>
                    );
                  })}
                </SummaryList>
                <SummaryList title="Attendees" empty="Nobody joined.">
                  {summary.data.attendee_ids.map((id) => (
                    <li key={id} className="py-1.5">
                      {names.get(id) ?? id}
                    </li>
                  ))}
                </SummaryList>
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-card px-4 py-3 ring-1 ring-foreground/10">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="text-2xl font-bold tabular-nums">{value}</dd>
    </div>
  );
}

function SummaryList({
  title,
  empty,
  children,
}: {
  title: string;
  empty: string;
  children: React.ReactNode[];
}) {
  return (
    <section className="flex flex-col gap-1">
      <h3 className="text-sm font-semibold">{title}</h3>
      {children.length ? (
        <ul className="divide-y text-sm">{children}</ul>
      ) : (
        <p className="text-sm text-muted-foreground">{empty}</p>
      )}
    </section>
  );
}
