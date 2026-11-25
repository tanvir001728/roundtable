import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, toApiError, unwrap } from "./api";

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: () => unwrap(api.GET("/api/me")) });

export const useUsers = () => useQuery({ queryKey: ["users"], queryFn: () => unwrap(api.GET("/api/users")) });

export const useTeam = (teamId: string) =>
  useQuery({
    queryKey: ["team", teamId],
    queryFn: () => unwrap(api.GET("/api/teams/{team_id}", { params: { path: { team_id: teamId } } })),
  });

export function useSignIn() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) => unwrap(api.POST("/api/auth/login", { body: { user_id: userId } })),
    onSuccess: () => queryClient.invalidateQueries(),
  });
}

export function useSignOut() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(api.POST("/api/auth/logout")),
    onSuccess: () => queryClient.clear(),
  });
}

export const useScorecard = (teamId: string) =>
  useQuery({
    queryKey: ["scorecard", teamId],
    queryFn: () =>
      unwrap(api.GET("/api/teams/{team_id}/scorecard", { params: { path: { team_id: teamId } } })),
  });

type Cell = { measurableId: string; week: string };

export function useSaveScore(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ measurableId, week, value }: Cell & { value: string }) => {
      const path = { team_id: teamId, measurable_id: measurableId, week_start: week };
      return value.trim() === ""
        ? unwrap(
            api.DELETE("/api/teams/{team_id}/measurables/{measurable_id}/scores/{week_start}", {
              params: { path },
            }),
          )
        : unwrap(
            api.PUT("/api/teams/{team_id}/measurables/{measurable_id}/scores/{week_start}", {
              params: { path },
              body: { value: value.trim() },
            }),
          );
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["scorecard", teamId] }),
  });
}

export function useMakeIssue(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ measurableId, week }: Cell) => {
      const { data, error, response } = await api.POST(
        "/api/teams/{team_id}/measurables/{measurable_id}/weeks/{week_start}/issue",
        { params: { path: { team_id: teamId, measurable_id: measurableId, week_start: week } } },
      );
      if (!response.ok || !data) throw toApiError(response, error);
      return { issue: data, created: response.status === 201 };
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["scorecard", teamId] });
      queryClient.invalidateQueries({ queryKey: ["issues", teamId] });
    },
  });
}
