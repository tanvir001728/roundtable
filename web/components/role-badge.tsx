import { Badge } from "@/components/ui/badge";

export const ROLE_LABELS: Record<string, string> = {
  admin: "Admin",
  team_member: "Team Member",
  observer: "Observer",
};

export function RoleBadge({ role }: { role: string }) {
  return <Badge variant={role === "observer" ? "outline" : "secondary"}>{ROLE_LABELS[role] ?? role}</Badge>;
}
