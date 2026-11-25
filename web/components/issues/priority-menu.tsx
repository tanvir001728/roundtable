"use client";

import { ChevronDown } from "lucide-react";

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { cn } from "@/lib/utils";

const LEVELS = [5, 4, 3, 2, 1];
const NONE = "none";

function pillClass(priority: number | null) {
  return cn(
    "inline-flex h-6 w-11 shrink-0 items-center justify-center gap-0.5 rounded-md text-xs font-semibold tabular-nums",
    priority === null ? "border border-dashed text-muted-foreground" : "bg-secondary",
  );
}

function describe(priority: number | null) {
  return priority === null ? "No priority" : `Priority ${priority} of 5`;
}

export function PriorityPill({ priority }: { priority: number | null }) {
  return (
    <span className={pillClass(priority)}>
      <span aria-hidden>{priority === null ? "–" : `P${priority}`}</span>
      <span className="sr-only">{describe(priority)}</span>
    </span>
  );
}

type Props = { priority: number | null; onChange: (priority: number | null) => void; disabled?: boolean };

export function PriorityMenu({ priority, onChange, disabled }: Props) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild disabled={disabled}>
        <button
          type="button"
          aria-label={`${describe(priority)}. Change priority`}
          className={cn(
            pillClass(priority),
            "outline-none hover:ring-1 hover:ring-border focus-visible:ring-3 focus-visible:ring-ring/50 disabled:opacity-50",
          )}
        >
          {priority === null ? "–" : `P${priority}`}
          <ChevronDown className="size-3 opacity-60" />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="min-w-44">
        <DropdownMenuLabel>Priority</DropdownMenuLabel>
        <DropdownMenuRadioGroup
          value={priority === null ? NONE : String(priority)}
          onValueChange={(value) => onChange(value === NONE ? null : Number(value))}
        >
          {LEVELS.map((level) => (
            <DropdownMenuRadioItem
              key={level}
              value={String(level)}
              aria-label={`P${level}${level === 5 ? ", most urgent" : level === 1 ? ", least urgent" : ""}`}
            >
              P{level}
              {level === 5 && <span className="text-muted-foreground">most urgent</span>}
              {level === 1 && <span className="text-muted-foreground">least urgent</span>}
            </DropdownMenuRadioItem>
          ))}
          <DropdownMenuSeparator />
          <DropdownMenuRadioItem value={NONE}>No priority</DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
