import { Badge } from "@/components/ui/badge";

const LABELS: Record<string, string> = { admin: "Admin", team_member: "Team Member", observer: "Observer" };

export function RoleBadge({ role }: { role: string }) {
  return <Badge variant={role === "observer" ? "outline" : "secondary"}>{LABELS[role] ?? role}</Badge>;
}
