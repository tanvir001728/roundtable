"use client";

import { CircleCheck, ListPlus } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import type { Schemas } from "@/lib/api";
import { localDay } from "@/lib/format";
import { useSetPriority } from "@/lib/queries";
import { cn } from "@/lib/utils";

import { PriorityMenu, PriorityPill } from "./priority-menu";
import { SolveForm } from "./solve-form";
import { TodoForm } from "./todo-form";

export type IssueForm = "todo" | "solve";

type Props = {
  teamId: string;
  issue: Schemas["IssueOut"];
  canWrite: boolean;
  form: IssueForm | null;
  onOpen: (form: IssueForm) => void;
  onClose: () => void;
};

export function IssueRow({ teamId, issue, canWrite, form, onOpen, onClose }: Props) {
  const setPriority = useSetPriority(teamId);
  const when = issue.solved_at
    ? `Solved ${localDay(issue.solved_at)}`
    : `Opened ${localDay(issue.created_at)}`;

  return (
    <li className={cn("-mx-3 flex items-start gap-3 rounded-md px-3 py-2", form && "bg-primary/[0.07]")}>
      {issue.solved_at ? (
        <span className="flex h-6 w-11 shrink-0 items-center justify-center text-emerald-700">
          <CircleCheck className="size-4" />
          <span className="sr-only">Solved</span>
        </span>
      ) : canWrite ? (
        <PriorityMenu
          priority={issue.priority}
          disabled={setPriority.isPending}
          onChange={(priority) =>
            setPriority.mutate(
              { issueId: issue.id, priority, version: issue.version },
              { onError: (e) => toast.error(e.message) },
            )
          }
        />
      ) : (
        <PriorityPill priority={issue.priority} />
      )}
      <div className="min-w-0 flex-1 leading-6">
        <span className="mr-2 font-medium">{issue.title}</span>
        <span className="text-xs text-muted-foreground @max-2xl:block">
          {issue.owner.name} · {when}
          {issue.source && " · From Scorecard"}
        </span>
        {issue.resolution_note && (
          <p className="mt-0.5 border-l-2 pl-2 text-xs leading-5 whitespace-pre-line text-muted-foreground">
            {issue.resolution_note}
          </p>
        )}
      </div>
      {canWrite && (
        <div className="flex shrink-0 items-center gap-1">
          {/* Close requests from outside clicks are ignored, so a stray click never loses what was typed. */}
          <Popover
            open={form === "todo"}
            onOpenChange={(isOpen) => {
              if (isOpen) onOpen("todo");
            }}
          >
            <PopoverTrigger asChild>
              <Button variant="ghost" size="xs" aria-label={`Add To-Do: ${issue.title}`}>
                <ListPlus />
                <span className="max-sm:sr-only">Add To-Do</span>
              </Button>
            </PopoverTrigger>
            <PopoverContent
              align="end"
              collisionPadding={16}
              onEscapeKeyDown={onClose}
              className="w-80 p-3"
              aria-label="Add a To-Do"
            >
              <TodoForm teamId={teamId} issue={issue} onDone={onClose} />
            </PopoverContent>
          </Popover>
          {!issue.solved_at && (
            <Popover
              open={form === "solve"}
              onOpenChange={(isOpen) => {
                if (isOpen) onOpen("solve");
              }}
            >
              <PopoverTrigger asChild>
                <Button variant="outline" size="xs" aria-label={`Solve: ${issue.title}`}>
                  <CircleCheck />
                  <span className="max-sm:sr-only">Solve</span>
                </Button>
              </PopoverTrigger>
              <PopoverContent
                align="end"
                collisionPadding={16}
                onEscapeKeyDown={onClose}
                className="w-80 p-3"
                aria-label="Solve this Issue"
              >
                <SolveForm teamId={teamId} issue={issue} onDone={onClose} />
              </PopoverContent>
            </Popover>
          )}
        </div>
      )}
    </li>
  );
}
