import { Suspense } from "react";
import FarmList from "@/components/farm-list";
import StatusLine from "@/components/status-line";

export default function Home() {
  return (
    <main className="mx-auto max-w-md px-4 py-6">
      <h1 className="text-2xl font-semibold">Farms</h1>
      <div className="mt-2 mb-6">
        <Suspense fallback={<p className="text-sm text-zinc-500">Checking services…</p>}>
          <StatusLine />
        </Suspense>
      </div>
      <Suspense fallback={<p>Loading farms…</p>}>
        <FarmList />
      </Suspense>
    </main>
  );
}
