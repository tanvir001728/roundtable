"use client";

import { ChevronRight, Circle, CircleCheck, CircleDot, TriangleAlert } from "lucide-react";
import { useState } from "react";

import { Progress } from "@/components/ui/progress";
import type { Schemas } from "@/lib/api";
import { shortDate } from "@/lib/format";
import { cn } from "@/lib/utils";

const STATUS = {
  on_track: { label: "On track", icon: CircleDot, className: "bg-emerald-50 text-emerald-800" },
  off_track: { label: "Off track", icon: TriangleAlert, className: "bg-red-50 text-red-800" },
  complete: { label: "Complete", icon: CircleCheck, className: "bg-secondary text-foreground" },
} as const;

export function RockRow({ rock }: { rock: Schemas["RockOut"] }) {
  const [open, setOpen] = useState(false);
  const status = STATUS[rock.status as keyof typeof STATUS] ?? STATUS.on_track;
  const done = rock.milestones.filter((milestone) => milestone.done).length;
  const listId = `rock-${rock.id}-milestones`;
  const progress = rock.milestones.length
    ? `${done} of ${rock.milestones.length} Milestones`
    : "No Milestones";

  return (
    <li className="py-1">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen(!open)}
        className="-mx-3 flex w-[calc(100%+1.5rem)] items-center gap-3 rounded-md px-3 py-1.5 text-left outline-none hover:bg-muted/60 focus-visible:ring-3 focus-visible:ring-ring/50"
      >
        <ChevronRight
          className={cn("size-4 shrink-0 text-muted-foreground transition-transform", open && "rotate-90")}
        />
        <span className="min-w-0 flex-1 leading-6">
          <span className="mr-2 font-medium">{rock.title}</span>
          <span className="text-xs text-muted-foreground @max-2xl:block">
            {rock.owner.name}
            <span className="sm:hidden"> · {progress}</span>
          </span>
        </span>
        <span
          className={cn(
            "inline-flex shrink-0 items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-medium",
            status.className,
          )}
        >
          <status.icon className="size-3.5" />
          {status.label}
        </span>
        <span className="flex w-36 shrink-0 flex-col gap-1 max-sm:hidden">
          <Progress
            value={rock.progress_percent}
            aria-label={`${rock.title} progress`}
            className="*:data-[slot=progress-indicator]:bg-foreground/70"
          />
          <span className="text-xs text-muted-foreground tabular-nums">{progress}</span>
        </span>
      </button>
      {open && (
        <ul id={listId} className="mt-1 mb-2 ml-7 flex flex-col gap-1.5">
          {rock.milestones.map((milestone) => (
            <li key={milestone.id} className="flex items-center gap-2 text-sm">
              {milestone.done ? (
                <CircleCheck className="size-4 shrink-0 text-emerald-700" aria-label="Done" />
              ) : (
                <Circle className="size-4 shrink-0 text-muted-foreground" aria-label="Not done" />
              )}
              <span className={cn("min-w-0 flex-1", milestone.done && "text-muted-foreground line-through")}>
                {milestone.title}
              </span>
              <span className="shrink-0 text-xs text-muted-foreground">
                Due {shortDate(milestone.due_date)}
              </span>
            </li>
          ))}
          {rock.milestones.length === 0 && (
            <li className="text-sm text-muted-foreground">No Milestones yet.</li>
          )}
        </ul>
      )}
    </li>
  );
}
