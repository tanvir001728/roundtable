import type { Schemas } from "./api";

const SHORT_DATE = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

const LOCAL_DAY = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric" });

export function shortDate(isoDate: string): string {
  return SHORT_DATE.format(new Date(`${isoDate}T00:00:00Z`));
}

export function localDay(instant: string): string {
  return LOCAL_DAY.format(new Date(instant));
}

export function quarterLabel(quarter: string): string {
  const [year, q] = quarter.split("-");
  return `${q} ${year}`;
}

export function goalText(goal: Schemas["GoalOut"]): string {
  switch (goal.type) {
    case "at_least":
      return `≥ ${goal.value}`;
    case "at_most":
      return `≤ ${goal.value}`;
    case "between":
      return `${goal.min}–${goal.max}`;
    default:
      return `= ${goal.value}`;
  }
}
