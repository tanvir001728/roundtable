"use client";

import { CircleCheck, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { ListSkeleton } from "@/components/list-skeleton";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { Schemas } from "@/lib/api";
import { shortDate } from "@/lib/format";
import { useSetTodoDone, useTodos } from "@/lib/queries";

import { TodoRow } from "./todo-row";

type Todo = Schemas["TodoOut"];

export function TodosSection({ teamId, canWrite }: { teamId: string; canWrite: boolean }) {
  const todos = useTodos(teamId);
  const setDone = useSetTodoDone(teamId);
  const [tab, setTab] = useState<"open" | "done">("open");
  const all = todos.data?.todos ?? [];
  const open = all.filter((todo) => todo.done_at === null);
  const done = all
    .filter((todo) => todo.done_at !== null)
    .sort((a, b) => (b.done_at ?? "").localeCompare(a.done_at ?? ""));

  function toggle(todo: Todo, next: boolean) {
    setDone
      .mutateAsync({ todoId: todo.id, done: next })
      .then(() => {
        if (next) {
          toast.success("To-Do done", {
            description: todo.title,
            action: { label: "Undo", onClick: () => toggle(todo, false) },
          });
        }
      })
      .catch((e: Error) => toast.error(e.message));
  }

  function list(items: Todo[], empty: string) {
    if (todos.isPending) return <ListSkeleton label="Loading the To-Dos" />;
    if (todos.isError)
      return <p className="text-destructive">Couldn&apos;t load the To-Dos. Try refreshing.</p>;
    if (items.length === 0) return <p className="py-4 text-center text-muted-foreground">{empty}</p>;
    return (
      <ul className="@container divide-y">
        {items.map((todo) => (
          <TodoRow
            key={todo.id}
            todo={todo}
            canWrite={canWrite}
            pending={setDone.isPending && setDone.variables?.todoId === todo.id}
            onToggle={(next) => toggle(todo, next)}
          />
        ))}
      </ul>
    );
  }

  return (
    <Card id="todos" className="scroll-mt-6">
      <Tabs value={tab} onValueChange={(value) => setTab(value as "open" | "done")} className="gap-3">
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <CardTitle>To-Dos</CardTitle>
            <TabsList>
              <TabsTrigger value="open">Open{todos.data && ` (${open.length})`}</TabsTrigger>
              <TabsTrigger value="done">Done</TabsTrigger>
            </TabsList>
          </div>
          {todos.data && <Completion week={todos.data.last_closed_week} />}
        </CardHeader>
        <CardContent>
          <TabsContent value="open">
            {list(
              open,
              canWrite ? "Nothing open. To-Dos come from Issues: use Add To-Do on one." : "Nothing open.",
            )}
          </TabsContent>
          <TabsContent value="done">{list(done, "Nothing done yet.")}</TabsContent>
        </CardContent>
      </Tabs>
    </Card>
  );
}

function Completion({ week }: { week: Schemas["WeekCompletionOut"] }) {
  const result = week.completion;
  const label = `Week of ${shortDate(week.week)}`;
  if (!result) return <p className="text-xs text-muted-foreground">{label}: no To-Dos were due.</p>;
  return (
    <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
      {result.meets_target ? (
        <CircleCheck className="size-3.5 shrink-0 text-emerald-700" />
      ) : (
        <TriangleAlert className="size-3.5 shrink-0 text-red-700" />
      )}
      <span>
        {label}: {result.done} of {result.due} done ({result.rate_percent}%),{" "}
        {result.meets_target ? "meets" : "below"} the 90% target
      </span>
    </p>
  );
}
