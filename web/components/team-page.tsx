"use client";

import { useParams } from "next/navigation";

import { useTeam } from "@/lib/queries";

export function TeamPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const team = useTeam(teamId);

  if (team.isError)
    return <p className="text-muted-foreground">This team doesn&apos;t exist, or you can&apos;t open it.</p>;
  if (!team.data) return null;

  return <h1 className="text-2xl font-semibold">{team.data.name}</h1>;
}
