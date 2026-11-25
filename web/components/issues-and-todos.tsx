import { IssuesSection } from "@/components/issues/issues-section";
import { TodosSection } from "@/components/todos/todos-section";

export function IssuesAndTodos({ teamId, canWrite }: { teamId: string; canWrite: boolean }) {
  return (
    <div className="grid items-start gap-6 min-[1440px]:grid-cols-2">
      <IssuesSection teamId={teamId} canWrite={canWrite} />
      <TodosSection teamId={teamId} canWrite={canWrite} />
    </div>
  );
}
