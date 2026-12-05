import { getJson, requireEnv } from "@/lib/api";

export const SERVICES = [
  { name: "registry", envName: "REGISTRY_URL" },
  { name: "weather", envName: "WEATHER_URL" },
  { name: "planner", envName: "PLANNER_URL" },
  { name: "agent", envName: "AGENT_URL" },
] as const;

export async function isUp(name: string, envName: string): Promise<boolean> {
  const result = await getJson<{ status: string }>(
    `${name}-service`,
    `${requireEnv(envName)}/health`,
  );
  return result.ok;
}
