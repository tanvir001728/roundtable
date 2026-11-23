import { TeamList } from "@/components/team-list";

export default function Home() {
  return (
    <main className="mx-auto max-w-2xl p-8">
      <h1 className="text-2xl font-semibold">Roundtable</h1>
      <TeamList />
    </main>
  );
}
