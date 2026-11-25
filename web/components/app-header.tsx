"use client";

import { Check, ChevronsUpDown, LogOut } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect } from "react";

import { RoleBadge } from "@/components/role-badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ApiError } from "@/lib/api";
import { useMe, useSignOut } from "@/lib/queries";

export function AppHeader() {
  const { teamId } = useParams<{ teamId: string }>();
  const router = useRouter();
  const me = useMe();
  const signOut = useSignOut();

  useEffect(() => {
    if (me.error instanceof ApiError && me.error.status === 401) router.replace("/");
  }, [me.error, router]);

  if (!me.data) return null;
  const current = me.data.teams.find((team) => team.id === teamId);

  return (
    <header className="border-b">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
        <Link href="/" className="font-semibold">
          Roundtable
        </Link>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" size="sm">
              {current?.name ?? "Choose a team"}
              <ChevronsUpDown className="size-4 opacity-60" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start">
            <DropdownMenuLabel>Teams</DropdownMenuLabel>
            {me.data.teams.map((team) => (
              <DropdownMenuItem key={team.id} asChild>
                <Link href={`/teams/${team.id}`}>
                  {team.name}
                  {team.id === teamId && <Check className="ml-auto size-4" />}
                </Link>
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
        <div className="ml-auto flex items-center gap-2">
          <span className="text-sm">{me.data.name}</span>
          <RoleBadge role={me.data.role} />
          <Button
            variant="ghost"
            size="sm"
            onClick={() => signOut.mutate(undefined, { onSuccess: () => router.replace("/") })}
          >
            <LogOut className="size-4" />
            Sign out
          </Button>
        </div>
      </div>
    </header>
  );
}
