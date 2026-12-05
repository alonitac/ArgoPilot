import { getJson, requireEnv } from "@/lib/api";

export type PlanDay = {
  date: string;
  et0_mm: number;
  kc: number;
  litres: number;
  run_minutes: number;
  stale: boolean;
  bucket_level_mm: number;
};

export type Plan = { plot_id: string; days: PlanDay[] };

export function getPlan(plotId: string) {
  return getJson<Plan>(
    "planner-service",
    `${requireEnv("PLANNER_URL")}/v1/plots/${encodeURIComponent(plotId)}/plan?days=7`,
  );
}
