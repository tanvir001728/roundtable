"use client";

import { Eye } from "lucide-react";
import { useParams } from "next/navigation";

import { ScorecardSection } from "@/components/scorecard/scorecard-section";
import { Skeleton } from "@/components/ui/skeleton";
import { useTeam } from "@/lib/queries";

export function TeamPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const team = useTeam(teamId);

  if (team.isError) {
    return <p className="text-muted-foreground">This team doesn&apos;t exist, or you can&apos;t open it.</p>;
  }
  if (!team.data) return <Skeleton aria-label="Loading the team" className="h-8 w-48" />;

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">{team.data.name}</h1>
      {!team.data.can_write && (
        <p className="flex items-center gap-2 rounded-md border bg-muted/40 px-3 py-2 text-sm text-muted-foreground">
          <Eye className="size-4" />
          You&apos;re viewing as an Observer, so this team is read-only.
        </p>
      )}
      <ScorecardSection teamId={teamId} canWrite={team.data.can_write} />
    </div>
  );
}
