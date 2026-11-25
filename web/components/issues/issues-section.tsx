"use client";

import type { UseQueryResult } from "@tanstack/react-query";
import { useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { Schemas } from "@/lib/api";
import { type IssueStatus, useIssues } from "@/lib/queries";

import { AddIssueForm } from "./add-issue-form";
import { type IssueForm, IssueRow } from "./issue-row";

type Issue = Schemas["IssueOut"];

export function IssuesSection({ teamId, canWrite }: { teamId: string; canWrite: boolean }) {
  const [tab, setTab] = useState<IssueStatus>("open");
  const [active, setActive] = useState<{ issueId: string; form: IssueForm } | null>(null);
  const open = useIssues(teamId, "open");
  const solved = useIssues(teamId, "solved", tab === "solved");

  function list(query: UseQueryResult<Issue[]>, empty: string) {
    if (query.isPending) return <IssuesSkeleton />;
    if (query.isError)
      return <p className="text-destructive">Couldn&apos;t load the Issues. Try refreshing.</p>;
    if (query.data.length === 0) return <p className="py-4 text-center text-muted-foreground">{empty}</p>;
    return (
      <ul className="divide-y">
        {query.data.map((issue) => (
          <IssueRow
            key={issue.id}
            teamId={teamId}
            issue={issue}
            canWrite={canWrite}
            form={active?.issueId === issue.id ? active.form : null}
            onOpen={(form) => setActive({ issueId: issue.id, form })}
            onClose={() => setActive(null)}
          />
        ))}
      </ul>
    );
  }

  return (
    <Card id="issues" className="scroll-mt-6">
      <Tabs
        value={tab}
        onValueChange={(value) => {
          setTab(value as IssueStatus);
          setActive(null);
        }}
        className="gap-3"
      >
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <CardTitle>Issues</CardTitle>
            <TabsList>
              <TabsTrigger value="open">Open{open.data && ` (${open.data.length})`}</TabsTrigger>
              <TabsTrigger value="solved">Solved</TabsTrigger>
            </TabsList>
          </div>
        </CardHeader>
        <CardContent>
          <TabsContent value="open" className="flex flex-col gap-1">
            {canWrite && <AddIssueForm teamId={teamId} />}
            {list(
              open,
              canWrite
                ? "No open Issues. Add one when something needs the team's attention."
                : "No open Issues.",
            )}
          </TabsContent>
          <TabsContent value="solved">{list(solved, "No solved Issues yet.")}</TabsContent>
        </CardContent>
      </Tabs>
    </Card>
  );
}

function IssuesSkeleton() {
  return (
    <div aria-label="Loading the Issues" className="flex flex-col gap-3 py-2">
      {[0, 1, 2].map((row) => (
        <Skeleton key={row} className="h-7 w-full" />
      ))}
    </div>
  );
}
