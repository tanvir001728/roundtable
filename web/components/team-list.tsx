"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";

export function TeamList() {
  const teams = useQuery({
    queryKey: ["teams"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/teams");
      if (error) throw new Error("Couldn't load the teams");
      return data;
    },
  });

  if (teams.isPending) return <p className="mt-4 text-gray-500">Loading teams…</p>;
  if (teams.isError) return <p className="mt-4 text-red-600">Couldn&apos;t load the teams.</p>;

  return (
    <ul className="mt-4 divide-y rounded-lg border">
      {teams.data.map((team) => (
        <li key={team.id} className="px-4 py-3">
          {team.name}
        </li>
      ))}
    </ul>
  );
}
