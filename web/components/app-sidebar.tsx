"use client";

import { Check, ChevronsUpDown, LayoutDashboard, LogIn, LogOut, Play, Presentation } from "lucide-react";
import Link from "next/link";
import { useParams, usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { toast } from "sonner";

import { Brand } from "@/components/brand";
import { ROLE_LABELS } from "@/components/role-badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { UserAvatar } from "@/components/user-avatar";
import { ApiError, type Schemas } from "@/lib/api";
import { useActiveMeeting, useJoinMeeting, useMe, useSignOut, useStartMeeting, useTeam } from "@/lib/queries";
import { cn } from "@/lib/utils";

const SECTIONS = [
  { id: "scorecard", label: "Scorecard" },
  { id: "issues", label: "Issues" },
  { id: "todos", label: "To-Dos" },
  { id: "rocks", label: "Rocks" },
];

type Me = Schemas["MeOut"];

export function AppSidebar() {
  const { teamId } = useParams<{ teamId: string }>();
  const router = useRouter();
  const me = useMe();

  useEffect(() => {
    if (me.error instanceof ApiError && me.error.status === 401) router.replace("/");
  }, [me.error, router]);

  if (!me.data) return <SidebarFrame />;

  return (
    <SidebarFrame
      wide={
        <>
          <TeamSwitcher me={me.data} teamId={teamId} />
          <MeetingButton teamId={teamId} me={me.data} />
          <TeamNav teamId={teamId} />
          <div className="mt-auto">
            <AccountMenu me={me.data} />
          </div>
        </>
      }
      narrow={
        <>
          <TeamSwitcher me={me.data} teamId={teamId} compact />
          <div className="ml-auto flex items-center gap-2">
            <MeetingButton teamId={teamId} me={me.data} compact />
            <AccountMenu me={me.data} compact />
          </div>
        </>
      }
    />
  );
}

export function SidebarFrame({ wide, narrow }: { wide?: ReactNode; narrow?: ReactNode }) {
  return (
    <>
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col gap-5 border-r bg-sidebar p-3 lg:flex">
        <div className="px-2 pt-2">
          <Brand />
        </div>
        {wide}
      </aside>
      <header className="flex h-14 items-center gap-3 border-b bg-sidebar px-4 lg:hidden">
        <Brand />
        {narrow}
      </header>
    </>
  );
}

function TeamSwitcher({ me, teamId, compact }: { me: Me; teamId: string; compact?: boolean }) {
  const current = me.teams.find((team) => team.id === teamId);
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" className={cn("justify-between bg-card", !compact && "h-10 w-full")}>
          <span className="truncate">{current?.name ?? "Choose a team"}</span>
          <ChevronsUpDown className="opacity-60" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent
        align="start"
        className={cn(!compact && "w-(--radix-dropdown-menu-trigger-width)")}
      >
        <DropdownMenuLabel>Teams</DropdownMenuLabel>
        {me.teams.map((team) => (
          <DropdownMenuItem key={team.id} asChild>
            <Link href={`/teams/${team.id}`}>
              {team.name}
              {team.id === teamId && <Check className="ml-auto" />}
            </Link>
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function MeetingButton({ teamId, me, compact }: { teamId: string; me: Me; compact?: boolean }) {
  const pathname = usePathname();
  const router = useRouter();
  const meeting = useActiveMeeting(teamId).data;
  const canWrite = useTeam(teamId).data?.can_write ?? false;
  const start = useStartMeeting(teamId);
  const join = useJoinMeeting(teamId);
  const href = `/teams/${teamId}/meeting`;
  const live = meeting && !meeting.ended_at ? meeting : null;
  if (pathname === href || (!live && !canWrite)) return null;

  const joined = live?.attendees.some((person) => person.id === me.id);
  const label = !live ? "Start meeting" : joined ? "Back to meeting" : "Join meeting";
  const Icon = !live ? Play : joined ? Presentation : LogIn;
  const go = { onSuccess: () => router.push(href), onError: (e: Error) => toast.error(e.message) };

  function act() {
    if (!live) start.mutate(undefined, go);
    else if (joined) router.push(href);
    else join.mutate(live.id, go);
  }

  return (
    <Button
      size={compact ? "icon" : "lg"}
      className={cn(!compact && "h-10 w-full")}
      disabled={start.isPending || join.isPending}
      onClick={act}
    >
      <Icon />
      <span className={cn(compact && "sr-only")}>{label}</span>
    </Button>
  );
}

function TeamNav({ teamId }: { teamId: string }) {
  const pathname = usePathname();
  const meeting = useActiveMeeting(teamId).data;
  const home = `/teams/${teamId}`;
  const active = pathname === home;
  const inMeeting = pathname === `${home}/meeting`;
  return (
    <nav aria-label="Team" className="flex flex-col gap-0.5 text-sm">
      <Link
        href={home}
        aria-current={active ? "page" : undefined}
        className={cn(
          "flex items-center gap-2.5 rounded-lg px-2 py-2 font-medium hover:bg-sidebar-accent",
          active && "bg-sidebar-accent",
        )}
      >
        <LayoutDashboard className={cn("size-4", active ? "text-primary" : "text-muted-foreground")} />
        Team page
      </Link>
      {SECTIONS.map((section) => (
        <Link
          key={section.id}
          href={`${home}#${section.id}`}
          className="rounded-lg py-1.5 pr-2 pl-[2.125rem] text-muted-foreground hover:bg-sidebar-accent hover:text-foreground"
        >
          {section.label}
        </Link>
      ))}
      <Link
        href={`${home}/meeting`}
        aria-current={inMeeting ? "page" : undefined}
        className={cn(
          "mt-1 flex items-center gap-2.5 rounded-lg px-2 py-2 font-medium hover:bg-sidebar-accent",
          inMeeting && "bg-sidebar-accent",
        )}
      >
        <Presentation className={cn("size-4", inMeeting ? "text-primary" : "text-muted-foreground")} />
        Meeting
        {meeting && !meeting.ended_at && (
          <span className="ml-auto flex items-center gap-1.5 text-xs font-normal text-emerald-700">
            <span aria-hidden className="size-1.5 rounded-full bg-emerald-600" />
            Live
          </span>
        )}
      </Link>
    </nav>
  );
}

function AccountMenu({ me, compact }: { me: Me; compact?: boolean }) {
  const router = useRouter();
  const signOut = useSignOut();
  const role = ROLE_LABELS[me.role] ?? me.role;
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button
          type="button"
          aria-label={`${me.name}, ${role}: account menu`}
          className={cn(
            "flex items-center gap-2.5 text-left outline-none hover:bg-sidebar-accent focus-visible:ring-3 focus-visible:ring-ring/50",
            compact ? "rounded-full" : "w-full rounded-lg p-2",
          )}
        >
          <UserAvatar name={me.name} />
          {!compact && (
            <>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium">{me.name}</span>
                <span className="block text-xs text-muted-foreground">{role}</span>
              </span>
              <ChevronsUpDown className="size-4 text-muted-foreground" />
            </>
          )}
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent
        side={compact ? "bottom" : "top"}
        align={compact ? "end" : "start"}
        className="min-w-52"
      >
        <DropdownMenuLabel>
          <span className="block text-sm font-medium text-foreground">{me.name}</span>
          <span className="block font-normal">{role}</span>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onSelect={() =>
            signOut.mutate(undefined, {
              onSuccess: () => router.replace("/"),
              onError: () => toast.error("Couldn't sign you out. Try again."),
            })
          }
        >
          <LogOut />
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
