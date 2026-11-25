"use client";

import { Flag } from "lucide-react";
import { useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { goalText, shortDate } from "@/lib/format";
import { useScorecard } from "@/lib/queries";
import { cn } from "@/lib/utils";

import { CellValue, ScoreCell, STATUS_STYLES } from "./score-cell";

export function ScorecardSection({ teamId, canWrite }: { teamId: string; canWrite: boolean }) {
  const scorecard = useScorecard(teamId);
  const [editing, setEditing] = useState<string | null>(null);

  const order = canWrite
    ? (scorecard.data?.measurables.flatMap((m) => m.cells.map((c) => `${m.id}|${c.week}`)) ?? [])
    : [];

  function done(key: string, move?: 1 | -1) {
    setEditing(move ? (order[order.indexOf(key) + move] ?? null) : null);
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <CardTitle>Scorecard</CardTitle>
          <Legend />
        </div>
      </CardHeader>
      <CardContent className="overflow-x-auto">
        {scorecard.isPending && <ScorecardSkeleton />}
        {scorecard.isError && (
          <p className="text-destructive">Couldn&apos;t load the Scorecard. Try refreshing.</p>
        )}
        {scorecard.data && (
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="text-muted-foreground">
                <th className="sticky left-0 bg-card py-2 pr-4 text-left font-medium">Measurable</th>
                {scorecard.data.weeks.map((week) => (
                  <th
                    key={week}
                    scope="col"
                    className={cn(
                      "px-2 py-2 text-right font-medium whitespace-nowrap",
                      week === scorecard.data.current_week && "text-foreground",
                    )}
                  >
                    {shortDate(week)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {scorecard.data.measurables.map((measurable) => (
                <tr key={measurable.id} className="border-t">
                  <th scope="row" className="sticky left-0 bg-card py-2 pr-4 text-left font-normal">
                    <div className="font-medium">{measurable.name}</div>
                    <div className="text-xs text-muted-foreground">
                      {goalText(measurable.goal)} {measurable.unit} · {measurable.owner.name}
                    </div>
                  </th>
                  {measurable.cells.map((cell) => {
                    const key = `${measurable.id}|${cell.week}`;
                    return (
                      <ScoreCell
                        key={cell.week}
                        teamId={teamId}
                        measurable={measurable}
                        cell={cell}
                        canWrite={canWrite}
                        editing={editing === key}
                        onEdit={() => setEditing(key)}
                        onDone={(move) => done(key, move)}
                      />
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </CardContent>
    </Card>
  );
}

function Legend() {
  const swatch = "inline-flex h-5 min-w-8 items-center justify-end rounded px-1.5 tabular-nums";
  return (
    <ul
      aria-label="Status key"
      className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground"
    >
      <li className="flex items-center gap-1.5">
        <span className={cn(swatch, STATUS_STYLES.on_track)}>12</span>On track
      </li>
      <li className="flex items-center gap-1.5">
        <span className={cn(swatch, STATUS_STYLES.off_track)}>
          <CellValue cell={{ status: "off_track", value: "9" }} />
        </span>
        Off track
      </li>
      <li className="flex items-center gap-1.5">
        <span className={cn(swatch, STATUS_STYLES.pending)} />
        Pending: no score yet this week
      </li>
      <li className="flex items-center gap-1.5">
        <Flag className="size-3 fill-current text-red-700" />
        Open Issue
      </li>
    </ul>
  );
}

function ScorecardSkeleton() {
  return (
    <div aria-label="Loading the Scorecard" className="flex flex-col gap-3 py-2">
      {[0, 1, 2, 3, 4].map((row) => (
        <Skeleton key={row} className="h-8 w-full" />
      ))}
    </div>
  );
}
