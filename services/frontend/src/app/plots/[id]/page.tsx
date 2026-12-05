import Link from "next/link";
import { Suspense } from "react";
import PlotDetail from "@/components/plot-detail";
import StatusLine from "@/components/status-line";

export default function PlotPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <main className="mx-auto max-w-md px-4 py-6">
      <Link href="/" className="text-sm text-zinc-600 underline">
        ← Farms
      </Link>
      <div className="mt-2 mb-4">
        <Suspense fallback={<p className="text-sm text-zinc-500">Checking services…</p>}>
          <StatusLine />
        </Suspense>
      </div>
      <Suspense fallback={<p>Loading plan…</p>}>
        <PlotDetail params={params} />
      </Suspense>
    </main>
  );
}
