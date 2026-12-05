import ErrorBox from "@/components/error-box";
import { getPlan } from "@/lib/planner";
import { getPlot } from "@/lib/registry";

export default async function PlotDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [plot, plan] = await Promise.all([getPlot(id), getPlan(id)]);

  return (
    <>
      {!plot.ok && <ErrorBox message={plot.message} />}

      {plot.ok && <h1 className="text-2xl font-semibold">{plot.data.name}</h1>}
      {plot.ok && (
        <p className="text-sm text-zinc-600">
          {plot.data.crop_id}, {plot.data.area_m2} m²
        </p>
      )}

      {!plan.ok && (
        <div className="mt-6">
          <ErrorBox message={`No plan available: ${plan.message}`} />
        </div>
      )}

      {plan.ok && (
        <>
          <section className="mt-6 rounded-lg bg-emerald-50 p-6 text-center">
            <p className="text-sm text-zinc-600">Today</p>
            <p className="mt-1 text-3xl font-bold">
              {plan.data.days[0].run_minutes > 0
                ? `Water for ${plan.data.days[0].run_minutes} minutes`
                : "No irrigation today"}
            </p>
            {plan.data.days[0].stale && (
              <p className="mt-2 text-sm font-medium text-amber-700">
                Stale forecast: weather data is from an earlier fetch.
              </p>
            )}
          </section>

          <h2 className="mt-8 mb-2 text-lg font-medium">7-day plan</h2>
          <ul className="divide-y rounded-lg border text-sm">
            {plan.data.days.map((day) => (
              <li key={day.date} className="flex flex-wrap items-baseline justify-between gap-x-3 px-4 py-3">
                <span className="font-medium">{day.date}</span>
                <span>ET0 {day.et0_mm} mm</span>
                <span>Kc {day.kc}</span>
                <span className="font-medium">
                  {day.run_minutes > 0 ? `${day.run_minutes} min (${day.litres} L)` : "no water"}
                </span>
                <span className="text-zinc-500">bucket {day.bucket_level_mm} mm</span>
                {day.stale && <span className="font-medium text-amber-700">stale</span>}
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}
