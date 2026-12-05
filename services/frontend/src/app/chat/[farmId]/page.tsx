import Link from "next/link";
import { Suspense } from "react";
import ChatPanel from "@/components/chat-panel";
import StatusLine from "@/components/status-line";

async function FarmChat({ params }: { params: Promise<{ farmId: string }> }) {
  const { farmId } = await params;
  return <ChatPanel farmId={farmId} />;
}

export default function ChatPage({ params }: { params: Promise<{ farmId: string }> }) {
  return (
    <main className="mx-auto max-w-md px-4 py-6">
      <Link href="/" className="text-sm text-zinc-600 underline">
        ← Farms
      </Link>
      <h1 className="mt-2 text-2xl font-semibold">Assistant</h1>
      <div className="mt-2 mb-4">
        <Suspense fallback={<p className="text-sm text-zinc-500">Checking services…</p>}>
          <StatusLine />
        </Suspense>
      </div>
      <Suspense fallback={<p>Loading chat…</p>}>
        <FarmChat params={params} />
      </Suspense>
    </main>
  );
}
