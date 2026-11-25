import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, type Schemas, toApiError, unwrap } from "./api";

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
    mutationFn: async ({
      measurableId,
      week,
      value,
      version,
    }: Cell & { value: string; version: number | null }) => {
      const path = { team_id: teamId, measurable_id: measurableId, week_start: week };
      if (value.trim() !== "") {
        return unwrap(
          api.PUT("/api/teams/{team_id}/measurables/{measurable_id}/scores/{week_start}", {
            params: { path },
            body: { value: value.trim(), version },
          }),
        );
      }
      if (version === null) return;
      return unwrap(
        api.DELETE("/api/teams/{team_id}/measurables/{measurable_id}/scores/{week_start}", {
          params: { path, query: { version } },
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

export type IssueStatus = "open" | "solved";

export const useIssues = (teamId: string, status: IssueStatus, enabled = true) =>
  useQuery({
    queryKey: ["issues", teamId, status],
    queryFn: () =>
      unwrap(
        api.GET("/api/teams/{team_id}/issues", { params: { path: { team_id: teamId }, query: { status } } }),
      ),
    enabled,
  });

export function useCreateIssue(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { title: string; priority: number | null }) =>
      unwrap(api.POST("/api/teams/{team_id}/issues", { params: { path: { team_id: teamId } }, body })),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["issues", teamId] }),
  });
}

export function useSetPriority(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      issueId,
      priority,
      version,
    }: {
      issueId: string;
      priority: number | null;
      version: number;
    }) =>
      unwrap(
        api.PATCH("/api/teams/{team_id}/issues/{issue_id}", {
          params: { path: { team_id: teamId, issue_id: issueId } },
          body: { priority, version },
        }),
      ),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["issues", teamId] }),
  });
}

export function useSolveIssue(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ issueId, note }: { issueId: string; note: string }) =>
      unwrap(
        api.POST("/api/teams/{team_id}/issues/{issue_id}/solve", {
          params: { path: { team_id: teamId, issue_id: issueId } },
          body: { resolution_note: note },
        }),
      ),
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["issues", teamId] });
      queryClient.invalidateQueries({ queryKey: ["scorecard", teamId] });
    },
  });
}

export function useAddTodo(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ issueId, title, ownerId }: { issueId: string; title: string; ownerId: string }) =>
      unwrap(
        api.POST("/api/teams/{team_id}/issues/{issue_id}/todos", {
          params: { path: { team_id: teamId, issue_id: issueId } },
          body: { title, owner_id: ownerId },
        }),
      ),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["todos", teamId] }),
  });
}

export const useTodos = (teamId: string) =>
  useQuery({
    queryKey: ["todos", teamId],
    queryFn: () => unwrap(api.GET("/api/teams/{team_id}/todos", { params: { path: { team_id: teamId } } })),
  });

export function useSetTodoDone(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ todoId, done }: { todoId: string; done: boolean }) => {
      const params = { params: { path: { team_id: teamId, todo_id: todoId } } };
      return unwrap(
        done
          ? api.POST("/api/teams/{team_id}/todos/{todo_id}/done", params)
          : api.DELETE("/api/teams/{team_id}/todos/{todo_id}/done", params),
      );
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["todos", teamId] }),
  });
}

export const useRocks = (teamId: string) =>
  useQuery({
    queryKey: ["rocks", teamId],
    queryFn: () => unwrap(api.GET("/api/teams/{team_id}/rocks", { params: { path: { team_id: teamId } } })),
  });

export type Meeting = Schemas["MeetingStateOut"];

export const useActiveMeeting = (teamId: string) =>
  useQuery({
    queryKey: ["meeting", teamId],
    queryFn: async (): Promise<Meeting | null> => {
      const { data, error, response } = await api.GET("/api/teams/{team_id}/meetings/active", {
        params: { path: { team_id: teamId } },
      });
      if (response.status === 404) return null;
      if (!response.ok || !data) throw toApiError(response, error);
      return data;
    },
  });

function useMeetingAction<Input>(teamId: string, request: (input: Input) => Promise<Meeting>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: request,
    onSuccess: (meeting) => queryClient.setQueryData(["meeting", teamId], meeting),
    onError: () => queryClient.invalidateQueries({ queryKey: ["meeting", teamId] }),
  });
}

export const useStartMeeting = (teamId: string) =>
  useMeetingAction(teamId, () =>
    unwrap(api.POST("/api/teams/{team_id}/meetings", { params: { path: { team_id: teamId } } })),
  );

export const useJoinMeeting = (teamId: string) =>
  useMeetingAction(teamId, (meetingId: string) =>
    unwrap(
      api.POST("/api/teams/{team_id}/meetings/{meeting_id}/join", {
        params: { path: { team_id: teamId, meeting_id: meetingId } },
      }),
    ),
  );

export const useAdvanceMeeting = (teamId: string) =>
  useMeetingAction(
    teamId,
    ({ meetingId, from }: { meetingId: string; from: NonNullable<Meeting["section"]> }) =>
      unwrap(
        api.POST("/api/teams/{team_id}/meetings/{meeting_id}/advance", {
          params: { path: { team_id: teamId, meeting_id: meetingId } },
          body: { from_section: from },
        }),
      ),
  );

export const useEndMeeting = (teamId: string) =>
  useMeetingAction(teamId, (meetingId: string) =>
    unwrap(
      api.POST("/api/teams/{team_id}/meetings/{meeting_id}/end", {
        params: { path: { team_id: teamId, meeting_id: meetingId } },
      }),
    ),
  );

export const useRateMeeting = (teamId: string) =>
  useMeetingAction(teamId, ({ meetingId, rating }: { meetingId: string; rating: number }) =>
    unwrap(
      api.PUT("/api/teams/{team_id}/meetings/{meeting_id}/rating", {
        params: { path: { team_id: teamId, meeting_id: meetingId } },
        body: { rating },
      }),
    ),
  );

export type MeetingSummary = {
  scorecard_week: string;
  measurable_status: Record<string, Schemas["CellOut"]["status"]>;
  issues_solved: string[];
  todos_created: string[];
  attendee_ids: string[];
  rating: number | null;
};

export const useMeetingSummary = (teamId: string, meetingId: string) =>
  useQuery({
    queryKey: ["meeting-summary", teamId, meetingId],
    queryFn: async () =>
      (await unwrap(
        api.GET("/api/teams/{team_id}/meetings/{meeting_id}/summary", {
          params: { path: { team_id: teamId, meeting_id: meetingId } },
        }),
      )) as MeetingSummary,
    staleTime: Infinity,
  });
