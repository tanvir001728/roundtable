import { ChevronRight, CircleCheck } from "lucide-react";
import { Fragment } from "react";

import type { Meeting } from "@/lib/queries";
import { cn } from "@/lib/utils";

export const AGENDA = [
  { id: "scorecard", label: "Scorecard" },
  { id: "ids", label: "IDS" },
  { id: "conclude", label: "Conclude" },
] as const;

export function Agenda({ meeting }: { meeting: Meeting }) {
  const current = AGENDA.findIndex((step) => step.id === meeting.section);

  return (
    <ol aria-label="Agenda" className="flex flex-wrap items-center gap-1">
      {AGENDA.map((step, index) => (
        <Fragment key={step.id}>
          {index > 0 && <ChevronRight aria-hidden className="size-4 text-muted-foreground" />}
          <li
            aria-current={index === current ? "step" : undefined}
            className={cn(
              "flex items-center gap-1.5 rounded-md px-2.5 py-1 text-sm",
              index === current ? "bg-primary/10 font-semibold" : "text-muted-foreground",
            )}
          >
            {index < current ? (
              <CircleCheck className="size-4 text-emerald-700" aria-label="Done" />
            ) : (
              <span
                aria-hidden
                className="flex size-4 items-center justify-center rounded-full border text-[10px] font-semibold"
              >
                {index + 1}
              </span>
            )}
            <span data-testid={index === current ? "current-section" : undefined}>{step.label}</span>
            <span className="text-xs font-normal text-muted-foreground">
              {meeting.section_minutes[step.id]} min
            </span>
          </li>
        </Fragment>
      ))}
    </ol>
  );
}
