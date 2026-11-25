import { UserAvatar } from "@/components/user-avatar";
import type { Meeting } from "@/lib/queries";

export function Attendees({ meeting }: { meeting: Meeting }) {
  return (
    <ul aria-label="Attendees" className="flex flex-wrap gap-2">
      {meeting.attendees.map((person) => (
        <li
          key={person.id}
          className="flex items-center gap-1.5 rounded-full border bg-card py-0.5 pr-3 pl-0.5 text-sm"
        >
          <UserAvatar name={person.name} className="size-6 text-[10px]" />
          {person.name}
          {person.id === meeting.facilitator.id && (
            <span className="text-xs text-muted-foreground">facilitator</span>
          )}
        </li>
      ))}
    </ul>
  );
}
