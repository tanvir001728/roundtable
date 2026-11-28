"use client";

import { Flag } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Popover, PopoverAnchor, PopoverContent } from "@/components/ui/popover";
import type { Schemas } from "@/lib/api";
import { shortDate } from "@/lib/format";
import { useMakeIssue, useSaveScore } from "@/lib/queries";
import { cn } from "@/lib/utils";

export const STATUS_STYLES = {
  on_track: "bg-emerald-50 text-emerald-900",
  off_track: "bg-red-50 text-red-900",
  pending: "bg-pending text-muted-foreground",
} as const;

export const STATUS_LABELS = { on_track: "on track", off_track: "off track", pending: "pending" } as const;
const NUMBER = /^-?\d+(\.\d+)?$/;

type Move = 1 | -1;
type Seen = { value: string; version: number | null };

type Props = {
  teamId: string;
  measurable: Schemas["ScorecardRowOut"];
  cell: Schemas["CellOut"];
  canWrite: boolean;
  reviewing: boolean;
  editing: boolean;
  onEdit: () => void;
  onDone: (move?: Move) => void;
};

export function ScoreCell({ teamId, measurable, cell, canWrite, reviewing, editing, onEdit, onDone }: Props) {
  const save = useSaveScore(teamId);
  const makeIssue = useMakeIssue(teamId);
  const button = useRef<HTMLButtonElement>(null);
  const wasEditing = useRef(false);
  const label = `${measurable.name}, week of ${shortDate(cell.week)}`;

  useEffect(() => {
    if (wasEditing.current && !editing && document.activeElement === document.body) button.current?.focus();
    wasEditing.current = editing;
  }, [editing]);

  function finish(value: string, seen: Seen, move?: Move): boolean {
    const trimmed = value.trim();
    if (trimmed !== "" && !NUMBER.test(trimmed)) {
      toast.error("Enter a number, like 12 or 3.5.");
      return false;
    }
    if (trimmed !== seen.value) {
      save.mutate(
        { measurableId: measurable.id, week: cell.week, value: trimmed, version: seen.version },
        { onError: (error) => toast.error(error.message) },
      );
    }
    onDone(move);
    return true;
  }

  function raiseIssue() {
    onDone();
    makeIssue.mutate(
      { measurableId: measurable.id, week: cell.week },
      {
        onSuccess: ({ issue, created }) =>
          toast.success(created ? `Issue ${issue.id} created` : `Already an open Issue: ${issue.id}`, {
            description: issue.title,
          }),
        onError: (error) => toast.error(error.message),
      },
    );
  }

  return (
    <td
      className={cn(
        "relative h-12 min-w-16 border-l text-right tabular-nums",
        STATUS_STYLES[cell.status],
        reviewing && "border-x-2 border-x-primary/40",
      )}
    >
      {editing ? (
        <CellEditor
          label={label}
          initial={cell.value ?? ""}
          version={cell.version}
          issue={cell.status === "off_track" ? { openId: cell.open_issue_id, title: label } : null}
          onFinish={finish}
          onCancel={() => onDone()}
          onRaiseIssue={raiseIssue}
        />
      ) : (
        <button
          ref={button}
          type="button"
          disabled={!canWrite || save.isPending || makeIssue.isPending}
          aria-label={`${label}: ${cell.value ?? "no score"}, ${STATUS_LABELS[cell.status]}`}
          onClick={onEdit}
          className="h-full w-full px-2 text-right enabled:cursor-pointer enabled:hover:bg-black/5 disabled:cursor-default"
        >
          {save.isPending || makeIssue.isPending ? "…" : <CellValue cell={cell} />}
        </button>
      )}
      {cell.open_issue_id && (
        <span
          title={`Open Issue ${cell.open_issue_id}`}
          className="pointer-events-none absolute top-0.5 left-0.5 text-red-700"
        >
          <Flag className="size-3 fill-current" />
        </span>
      )}
    </td>
  );
}

export function CellValue({ cell }: { cell: Pick<Schemas["CellOut"], "status" | "value"> }) {
  if (cell.status !== "off_track") return <>{cell.value ?? ""}</>;
  return (
    <>
      <span aria-hidden className="mr-1 text-[0.6rem]">
        ▼
      </span>
      {cell.value ?? "–"}
    </>
  );
}

type EditorProps = {
  label: string;
  initial: string;
  version: number | null;
  issue: { openId: string | null; title: string } | null;
  onFinish: (value: string, seen: Seen, move?: Move) => boolean;
  onCancel: () => void;
  onRaiseIssue: () => void;
};

function CellEditor({ label, initial, version, issue, onFinish, onCancel, onRaiseIssue }: EditorProps) {
  // What was on screen when editing began; a save from it is refused if someone has saved since.
  const [seen] = useState<Seen>({ value: initial, version });
  const [value, setValue] = useState(initial);
  const finished = useRef(false);
  const changed = value.trim() !== seen.value;
  const canRaise = issue !== null && issue.openId === null && !changed;

  function end(move?: Move) {
    if (!finished.current) finished.current = onFinish(value, seen, move);
  }

  function raise() {
    finished.current = true;
    onRaiseIssue();
  }

  return (
    <Popover open={issue !== null}>
      <PopoverAnchor asChild>
        <input
          autoFocus
          aria-label={`Score for ${label}`}
          inputMode="decimal"
          size={1}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onFocus={(event) => event.target.select()}
          onBlur={() => {
            if (document.hasFocus()) end();
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" && event.altKey && canRaise) {
              event.preventDefault();
              raise();
            } else if (event.key === "Enter") {
              event.preventDefault();
              end();
            } else if (event.key === "Tab") {
              event.preventDefault();
              end(event.shiftKey ? -1 : 1);
            } else if (event.key === "Escape") {
              finished.current = true;
              onCancel();
            }
          }}
          className="h-full w-full bg-background px-2 text-right outline-2 outline-ring"
        />
      </PopoverAnchor>
      {issue && (
        <PopoverContent
          side="bottom"
          align="start"
          className="w-72 p-3"
          onOpenAutoFocus={(event) => event.preventDefault()}
          onMouseDown={(event) => event.preventDefault()}
        >
          {issue.openId ? (
            <p className="flex items-center gap-2 text-sm">
              <Flag className="size-4 fill-current text-red-700" />
              This cell already has an open Issue, {issue.openId}.
            </p>
          ) : (
            <div className="flex flex-col gap-2">
              <Button
                variant="outline"
                className="w-full justify-start text-red-800"
                disabled={!canRaise}
                onClick={raise}
              >
                <Flag className="size-4" />
                Make it an Issue
                <kbd className="ml-auto text-xs font-normal text-muted-foreground">Alt+Enter</kbd>
              </Button>
              <p className="text-xs text-muted-foreground">
                {changed ? "Save or undo your change first." : `Creates “${issue.title}”, owned by you.`}
              </p>
            </div>
          )}
        </PopoverContent>
      )}
    </Popover>
  );
}
