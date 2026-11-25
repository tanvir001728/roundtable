"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Plus } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { FieldError } from "@/components/field-error";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { titleField } from "@/lib/forms";
import { useCreateIssue } from "@/lib/queries";

import { PriorityMenu } from "./priority-menu";

const schema = z.object({
  title: titleField("Give the Issue a title."),
  priority: z.number().int().min(1).max(5).nullable(),
});

export function AddIssueForm({ teamId }: { teamId: string }) {
  const create = useCreateIssue(teamId);
  const form = useForm({ resolver: zodResolver(schema), defaultValues: { title: "", priority: null } });
  const error = form.formState.errors.title?.message;

  const submit = form.handleSubmit((values) =>
    create.mutate(values, { onSuccess: () => form.reset(), onError: (e) => toast.error(e.message) }),
  );

  return (
    <form onSubmit={submit} className="flex flex-wrap items-start gap-2">
      <Controller
        name="priority"
        control={form.control}
        render={({ field }) => (
          <div className="flex h-8 items-center">
            <PriorityMenu priority={field.value} onChange={field.onChange} />
          </div>
        )}
      />
      <div className="flex min-w-40 flex-1 flex-col gap-1">
        <Input
          {...form.register("title", {
            onBlur: () => {
              if (form.getValues("title").trim() === "") form.clearErrors("title");
            },
          })}
          placeholder="Add an Issue…"
          aria-label="New Issue title"
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? "new-issue-error" : undefined}
          autoComplete="off"
        />
        <FieldError id="new-issue-error" message={error} />
      </div>
      <Button type="submit" variant="outline" disabled={create.isPending}>
        <Plus />
        <span className="max-sm:sr-only">Add Issue</span>
      </Button>
    </form>
  );
}
