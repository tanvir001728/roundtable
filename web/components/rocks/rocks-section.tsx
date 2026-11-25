"use client";

import { ListSkeleton } from "@/components/list-skeleton";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { quarterLabel } from "@/lib/format";
import { useRocks } from "@/lib/queries";

import { RockRow } from "./rock-row";

export function RocksSection({ teamId }: { teamId: string }) {
  const rocks = useRocks(teamId);

  return (
    <Card id="rocks" className="scroll-mt-6">
      <CardHeader>
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <CardTitle>Rocks</CardTitle>
          {rocks.data?.[0] && (
            <span className="text-xs text-muted-foreground">{quarterLabel(rocks.data[0].quarter)}</span>
          )}
        </div>
      </CardHeader>
      <CardContent>
        {rocks.isPending && <ListSkeleton label="Loading the Rocks" />}
        {rocks.isError && <p className="text-destructive">Couldn&apos;t load the Rocks. Try refreshing.</p>}
        {rocks.data?.length === 0 && (
          <p className="py-4 text-center text-muted-foreground">No Rocks this quarter.</p>
        )}
        {rocks.data && rocks.data.length > 0 && (
          <ul className="@container divide-y">
            {rocks.data.map((rock) => (
              <RockRow key={rock.id} rock={rock} />
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
