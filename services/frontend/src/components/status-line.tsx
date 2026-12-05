import { isUp, SERVICES } from "@/lib/health";

export default async function StatusLine() {
  const states = await Promise.all(
    SERVICES.map(async (s) => ({ name: s.name, up: await isUp(s.name, s.envName) })),
  );
  return (
    <p className="text-sm text-zinc-600">
      {states.map((s) => (
        <span key={s.name} className="mr-3 whitespace-nowrap">
          {s.name}: {s.up ? "up" : "down"}
        </span>
      ))}
    </p>
  );
}
