"use client";

import { ChevronRight } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { toast } from "sonner";

import { Brand } from "@/components/brand";
import { RoleBadge } from "@/components/role-badge";
import { UserAvatar } from "@/components/user-avatar";
import { useMe, useSignIn, useUsers } from "@/lib/queries";

export function SignIn() {
  const router = useRouter();
  const me = useMe();
  const users = useUsers();
  const signIn = useSignIn();
  const firstTeam = me.data?.teams[0];

  useEffect(() => {
    if (firstTeam) router.replace(`/teams/${firstTeam.id}`);
  }, [firstTeam, router]);

  if (me.isPending || firstTeam) return null;

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-8 px-4 py-12">
      <Brand />
      <div className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold tracking-tight">Sign in</h1>
        <p className="text-muted-foreground">
          Pick who you are. Each person sees and does what their role allows.
        </p>
      </div>
      <ul className="divide-y overflow-hidden rounded-xl border bg-card">
        {users.data?.map((user) => (
          <li key={user.id}>
            <button
              type="button"
              onClick={() =>
                signIn.mutate(user.id, { onError: () => toast.error("Couldn't sign you in. Try again.") })
              }
              disabled={signIn.isPending}
              className="flex w-full items-center gap-3 px-4 py-3 text-left outline-none hover:bg-muted/60 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset disabled:opacity-50"
            >
              <UserAvatar name={user.name} />
              <span className="flex-1 font-medium">{user.name}</span>
              <RoleBadge role={user.role} />
              <ChevronRight className="size-4 text-muted-foreground" />
            </button>
          </li>
        ))}
      </ul>
      {users.isError && <p className="text-destructive">Couldn&apos;t load the people to sign in as.</p>}
    </main>
  );
}
