"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useEffect } from "react";

const REFETCH: Record<string, string[]> = {
  scores: ["scorecard"],
  issues: ["issues", "scorecard"],
  todos: ["todos"],
};
const MAX_RETRY_MS = 30_000;

export function LiveUpdates() {
  const { teamId } = useParams<{ teamId: string }>();
  const queryClient = useQueryClient();

  useEffect(() => {
    let source: EventSource;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let failures = 0;

    function connect() {
      source = new EventSource(`/api/teams/${teamId}/events`);
      // The stream opens before the refetch, so a change made while disconnected is never missed.
      source.onopen = () => {
        failures = 0;
        queryClient.invalidateQueries({ predicate: (query) => query.queryKey[1] === teamId });
      };
      source.onerror = () => {
        if (source.readyState === EventSource.CLOSED) {
          retry = setTimeout(connect, Math.min(MAX_RETRY_MS, 1000 * 2 ** failures++));
        }
      };
      for (const [kind, names] of Object.entries(REFETCH)) {
        source.addEventListener(kind, () => {
          for (const name of names) queryClient.invalidateQueries({ queryKey: [name, teamId] });
        });
      }
      source.addEventListener("meeting", (event) => {
        queryClient.setQueryData(["meeting", teamId], JSON.parse((event as MessageEvent<string>).data));
      });
    }

    connect();
    return () => {
      clearTimeout(retry);
      source.close();
    };
  }, [teamId, queryClient]);

  return null;
}
