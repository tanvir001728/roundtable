import { CircleAlert } from "lucide-react";

import { Checkbox } from "@/components/ui/checkbox";
import type { Schemas } from "@/lib/api";
import { localDay, shortDate } from "@/lib/format";
import { cn } from "@/lib/utils";

type Props = {
  todo: Schemas["TodoOut"];
  canWrite: boolean;
  pending: boolean;
  onToggle: (done: boolean) => void;
};

export function TodoRow({ todo, canWrite, pending, onToggle }: Props) {
  const done = todo.done_at !== null;

  return (
    <li className="flex items-start gap-3 py-2">
      <Checkbox
        checked={done}
        disabled={!canWrite || pending}
        onCheckedChange={(value) => onToggle(value === true)}
        aria-label={`Done: ${todo.title}`}
        className="mt-1"
      />
      <div className="min-w-0 flex-1 leading-6">
        <span className={cn("mr-2 font-medium", done && "text-muted-foreground line-through")}>
          {todo.title}
        </span>
        <span className="text-xs text-muted-foreground @max-2xl:block">
          {todo.owner.name} ·{" "}
          {todo.done_at ? (
            `Done ${localDay(todo.done_at)}`
          ) : todo.overdue ? (
            <span className="inline-flex items-center gap-1 font-medium text-red-700">
              <CircleAlert className="size-3.5" />
              Overdue, was due {shortDate(todo.due_date)}
            </span>
          ) : (
            `Due ${shortDate(todo.due_date)}`
          )}
          {todo.source_issue_id && " · From an Issue"}
        </span>
      </div>
    </li>
  );
}
