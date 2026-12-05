import { getJson, requireEnv } from "@/lib/api";

export type Farm = { id: string; name: string };

export type Plot = {
  id: string;
  farm_id: string;
  name: string;
  area_m2: number;
  crop_id: string;
  planting_date: string;
  soil_id: string;
  row_spacing_m: number;
  emitter_spacing_m: number;
  emitter_id: string;
  lat: number;
  lon: number;
};

const SERVICE = "registry-service";

export function listFarms() {
  return getJson<Farm[]>(SERVICE, `${requireEnv("REGISTRY_URL")}/v1/farms`);
}

export function listPlots() {
  return getJson<Plot[]>(SERVICE, `${requireEnv("REGISTRY_URL")}/v1/plots`);
}

export function getPlot(id: string) {
  return getJson<Plot>(SERVICE, `${requireEnv("REGISTRY_URL")}/v1/plots/${encodeURIComponent(id)}`);
}
