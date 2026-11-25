"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { FieldError } from "@/components/field-error";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ApiError, type Schemas } from "@/lib/api";
import { useSolveIssue } from "@/lib/queries";

const schema = z.object({
  note: z.string().trim().min(1, "Say how it was solved.").max(2000, "Keep it to 2,000 characters or fewer."),
});

type Props = { teamId: string; issue: Schemas["IssueOut"]; onDone: () => void };

export function SolveForm({ teamId, issue, onDone }: Props) {
  const solve = useSolveIssue(teamId);
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { note: "" } });
  const error = form.formState.errors.note?.message;

  const submit = form.handleSubmit(({ note }) =>
    solve.mutate(
      { issueId: issue.id, note },
      {
        onSuccess: () => {
          toast.success("Issue solved", { description: issue.title });
          onDone();
        },
        onError: (e) => {
          toast.error(e.message);
          if (e instanceof ApiError && e.code === "issue_solved") onDone();
        },
      },
    ),
  );

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div className="flex flex-col gap-1.5">
        <Label htmlFor={`solve-note-${issue.id}`}>How was it solved?</Label>
        <Textarea
          id={`solve-note-${issue.id}`}
          className="min-h-20"
          autoFocus
          {...form.register("note")}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `solve-note-error-${issue.id}` : undefined}
          onKeyDown={(event) => {
            if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) submit();
          }}
        />
        <FieldError id={`solve-note-error-${issue.id}`} message={error} />
      </div>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" size="sm" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" size="sm" disabled={solve.isPending}>
          Solve Issue
        </Button>
      </div>
    </form>
  );
}
