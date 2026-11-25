"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { RoleBadge } from "@/components/role-badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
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
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 px-4 py-12">
      <div>
        <h1 className="text-2xl font-semibold">Roundtable</h1>
        <p className="text-muted-foreground">Where a leadership team runs its week.</p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Sign in</CardTitle>
          <CardDescription>
            Pick who you are. Each person sees and does what their role allows.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="divide-y">
            {users.data?.map((user) => (
              <li key={user.id}>
                <button
                  type="button"
                  onClick={() => signIn.mutate(user.id)}
                  disabled={signIn.isPending}
                  className="flex w-full items-center justify-between rounded-md px-2 py-2.5 text-left hover:bg-muted disabled:opacity-50"
                >
                  <span>{user.name}</span>
                  <RoleBadge role={user.role} />
                </button>
              </li>
            ))}
          </ul>
          {users.isError && <p className="text-destructive">Couldn&apos;t load the people to sign in as.</p>}
        </CardContent>
      </Card>
    </main>
  );
}
