import Link from "next/link";
import ErrorBox from "@/components/error-box";
import { listFarms, listPlots } from "@/lib/registry";

export default async function FarmList() {
  const [farms, plots] = await Promise.all([listFarms(), listPlots()]);

  if (!farms.ok) return <ErrorBox message={farms.message} />;
  if (!plots.ok) return <ErrorBox message={plots.message} />;
  if (farms.data.length === 0) return <p>No farms yet.</p>;

  return (
    <>
      {farms.data.map((farm) => (
        <section key={farm.id} className="mb-6">
          <div className="flex items-baseline justify-between">
            <h2 className="text-lg font-medium">{farm.name}</h2>
            <Link href={`/chat/${farm.id}`} className="text-sm text-zinc-600 underline">
              Assistant
            </Link>
          </div>
          <ul className="mt-2 divide-y rounded-lg border">
            {plots.data
              .filter((plot) => plot.farm_id === farm.id)
              .map((plot) => (
                <li key={plot.id}>
                  <Link href={`/plots/${plot.id}`} className="block px-4 py-3 hover:bg-zinc-50">
                    {plot.name}
                    <span className="ml-2 text-sm text-zinc-500">
                      {plot.crop_id}, {plot.area_m2} m²
                    </span>
                  </Link>
                </li>
              ))}
          </ul>
        </section>
      ))}
    </>
  );
}
