"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { FieldError } from "@/components/field-error";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { Schemas } from "@/lib/api";
import { titleField } from "@/lib/forms";
import { useAddTodo, useMe, useTeam } from "@/lib/queries";

const schema = z.object({
  title: titleField("Give the To-Do a title."),
  ownerId: z.string().min(1, "Choose who owns it."),
});

type Props = { teamId: string; issue: Schemas["IssueOut"]; onDone: () => void };

export function TodoForm({ teamId, issue, onDone }: Props) {
  const owners = useTeam(teamId).data?.eligible_owners ?? [];
  const me = useMe().data;
  const addTodo = useAddTodo(teamId);
  const fallback = owners.find((p) => p.id === issue.owner.id) ?? owners.find((p) => p.id === me?.id);
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: { title: "", ownerId: fallback?.id ?? "" },
  });
  const errors = form.formState.errors;

  const submit = form.handleSubmit(({ title, ownerId }) =>
    addTodo.mutate(
      { issueId: issue.id, title, ownerId },
      {
        onSuccess: (todo) => {
          toast.success(`To-Do added for ${todo.owner.name}`, { description: todo.title });
          onDone();
        },
        onError: (e) => toast.error(e.message),
      },
    ),
  );

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div className="flex flex-col gap-1.5">
        <Label htmlFor={`todo-title-${issue.id}`}>What needs doing?</Label>
        <Input
          id={`todo-title-${issue.id}`}
          autoFocus
          autoComplete="off"
          {...form.register("title")}
          aria-invalid={errors.title ? true : undefined}
          aria-describedby={errors.title ? `todo-title-error-${issue.id}` : undefined}
        />
        <FieldError id={`todo-title-error-${issue.id}`} message={errors.title?.message} />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor={`todo-owner-${issue.id}`}>Owner</Label>
        <select
          id={`todo-owner-${issue.id}`}
          {...form.register("ownerId")}
          aria-invalid={errors.ownerId ? true : undefined}
          aria-describedby={errors.ownerId ? `todo-owner-error-${issue.id}` : undefined}
          className="h-8 w-full rounded-lg border border-input bg-transparent px-2 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 aria-invalid:border-destructive"
        >
          <option value="" disabled>
            Choose an owner
          </option>
          {owners.map((person) => (
            <option key={person.id} value={person.id}>
              {person.name}
            </option>
          ))}
        </select>
        <FieldError id={`todo-owner-error-${issue.id}`} message={errors.ownerId?.message} />
        <p className="text-xs text-muted-foreground">Due a week from today.</p>
      </div>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" size="sm" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" size="sm" disabled={addTodo.isPending}>
          Add To-Do
        </Button>
      </div>
    </form>
  );
}
