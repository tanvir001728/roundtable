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
    let source: EventSource | null = null;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let failures = 0;

    function connect() {
      const stream = new EventSource(`/api/teams/${teamId}/events`);
      source = stream;
      // The stream opens before the refetch, so a change made while disconnected is never missed.
      stream.onopen = () => {
        failures = 0;
        queryClient.invalidateQueries({ predicate: (query) => query.queryKey[1] === teamId });
      };
      stream.onerror = () => {
        if (stream.readyState === EventSource.CLOSED) {
          retry = setTimeout(
            () => {
              if (!document.hidden) connect();
            },
            Math.min(MAX_RETRY_MS, 1000 * 2 ** failures++),
          );
        }
      };
      for (const [kind, names] of Object.entries(REFETCH)) {
        stream.addEventListener(kind, () => {
          for (const name of names) queryClient.invalidateQueries({ queryKey: [name, teamId] });
        });
      }
      stream.addEventListener("meeting", (event) => {
        queryClient.setQueryData(["meeting", teamId], JSON.parse((event as MessageEvent<string>).data));
      });
    }

    function disconnect() {
      clearTimeout(retry);
      source?.close();
      source = null;
    }

    // Over plain HTTP a browser allows six connections per site and each stream holds one,
    // so a hidden tab gives its stream back and reconnects when shown.
    function onVisibilityChange() {
      if (document.hidden) disconnect();
      else if (!source) connect();
    }

    if (!document.hidden) connect();
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => {
      document.removeEventListener("visibilitychange", onVisibilityChange);
      disconnect();
    };
  }, [teamId, queryClient]);

  return null;
}
