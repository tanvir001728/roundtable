"use client";

import { toast } from "sonner";

import { ListSkeleton } from "@/components/list-skeleton";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { UserAvatar } from "@/components/user-avatar";
import { shortDate } from "@/lib/format";
import { type Meeting, useIssues, useMe, useRateMeeting, useTodos } from "@/lib/queries";
import { cn } from "@/lib/utils";

const SCALE = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

type Props = { teamId: string; meeting: Meeting; canWrite: boolean };

export function Conclude({ teamId, meeting, canWrite }: Props) {
  return (
    <div className="grid items-start gap-6 lg:grid-cols-2">
      <Recap teamId={teamId} meeting={meeting} />
      <Ratings teamId={teamId} meeting={meeting} canWrite={canWrite} />
    </div>
  );
}

function Recap({ teamId, meeting }: { teamId: string; meeting: Meeting }) {
  const todos = useTodos(teamId);
  const solved = useIssues(teamId, "solved");
  const since = Date.parse(meeting.started_at);
  const created = (todos.data?.todos ?? []).filter((todo) => Date.parse(todo.created_at) >= since);
  const solvedHere = (solved.data ?? []).filter(
    (issue) => issue.solved_at && Date.parse(issue.solved_at) >= since,
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle>Recap</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-5">
        {todos.isPending || solved.isPending ? (
          <ListSkeleton label="Loading the recap" />
        ) : (
          <>
            <RecapList title={`To-Dos created (${created.length})`} empty="No new To-Dos in this meeting.">
              {created.map((todo) => (
                <li key={todo.id} className="py-1.5 leading-6">
                  <span className="mr-2 font-medium">{todo.title}</span>
                  <span className="text-xs text-muted-foreground">
                    {todo.owner.name} · Due {shortDate(todo.due_date)}
                  </span>
                </li>
              ))}
            </RecapList>
            <RecapList
              title={`Issues solved (${solvedHere.length})`}
              empty="No Issues solved in this meeting."
            >
              {solvedHere.map((issue) => (
                <li key={issue.id} className="py-1.5 leading-6">
                  <span className="font-medium">{issue.title}</span>
                  {issue.resolution_note && (
                    <p className="border-l-2 pl-2 text-xs leading-5 text-muted-foreground">
                      {issue.resolution_note}
                    </p>
                  )}
                </li>
              ))}
            </RecapList>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function RecapList({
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
        <ul className="divide-y">{children}</ul>
      ) : (
        <p className="text-sm text-muted-foreground">{empty}</p>
      )}
    </section>
  );
}

function Ratings({ teamId, meeting, canWrite }: Props) {
  const me = useMe().data;
  const rate = useRateMeeting(teamId);
  const joined = meeting.attendees.some((person) => person.id === me?.id);
  const ratings = new Map(meeting.ratings.map((entry) => [entry.user_id, entry.rating]));
  const mine = me ? ratings.get(me.id) : undefined;

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <CardTitle>Ratings</CardTitle>
          <span className="text-sm text-muted-foreground">
            {meeting.average_rating ? (
              <>
                Average <strong className="text-foreground">{meeting.average_rating}</strong>
              </>
            ) : (
              "No ratings yet"
            )}
          </span>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {canWrite && joined ? (
          <div className="flex flex-col gap-2">
            <p id="rating-label" className="text-sm font-medium">
              Your rating, from 1 to 10
            </p>
            <div role="group" aria-labelledby="rating-label" className="flex flex-wrap gap-1">
              {SCALE.map((value) => (
                <button
                  key={value}
                  type="button"
                  aria-pressed={mine === value}
                  disabled={rate.isPending}
                  onClick={() =>
                    rate.mutate(
                      { meetingId: meeting.id, rating: value },
                      { onError: (e) => toast.error(e.message) },
                    )
                  }
                  className={cn(
                    "size-9 rounded-md border bg-card text-sm font-semibold tabular-nums outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring/50 disabled:opacity-60",
                    mine === value && "border-foreground bg-foreground text-background hover:bg-foreground",
                  )}
                >
                  {value}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">
            {canWrite
              ? "Join the meeting to rate it."
              : "Attending Admins and Team Members rate the meeting."}
          </p>
        )}
        <ul aria-label="Ratings by attendee" className="divide-y">
          {meeting.attendees.map((person) => (
            <li key={person.id} className="flex items-center gap-2 py-1.5 text-sm">
              <UserAvatar name={person.name} className="size-6 text-[10px]" />
              <span className="flex-1">{person.name}</span>
              {person.role === "observer" ? (
                <span className="text-muted-foreground">Observer</span>
              ) : ratings.has(person.id) ? (
                <span className="font-semibold tabular-nums">{ratings.get(person.id)}</span>
              ) : (
                <span className="text-muted-foreground">Not rated yet</span>
              )}
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
