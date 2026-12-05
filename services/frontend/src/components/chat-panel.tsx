"use client";

import { type FormEvent, useState, useTransition } from "react";
import ErrorBox from "@/components/error-box";
import { answerApproval, type Approval, type ChatTurn, sendMessage } from "@/lib/agent";
import type { Result } from "@/lib/api";

type Line = { role: "grower" | "assistant"; text: string };

export default function ChatPanel({ farmId }: { farmId: string }) {
  const [threadId, setThreadId] = useState<string | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [approval, setApproval] = useState<Approval | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [pending, startTransition] = useTransition();

  function apply(result: Result<ChatTurn>) {
    if (!result.ok) {
      setError(result.message);
      return;
    }
    setThreadId(result.data.thread_id);
    setApproval(result.data.approval);
    if (result.data.reply) {
      const reply = result.data.reply;
      setLines((prev) => [...prev, { role: "assistant", text: reply }]);
    }
  }

  function send(event: FormEvent) {
    event.preventDefault();
    const text = input.trim();
    if (!text || approval) return;
    setInput("");
    setError(null);
    setLines((prev) => [...prev, { role: "grower", text }]);
    startTransition(async () => {
      try {
        apply(await sendMessage(farmId, threadId, text));
      } catch {
        setError("Assistant is unavailable");
      }
    });
  }

  function decide(approved: boolean) {
    if (!threadId) return;
    setError(null);
    startTransition(async () => {
      try {
        apply(await answerApproval(threadId, approved));
      } catch {
        setError("Assistant is unavailable");
      }
    });
  }

  return (
    <div className="flex flex-col gap-3">
      <ol className="flex flex-col gap-3">
        {lines.map((line, i) => (
          <li
            key={i}
            className={
              line.role === "grower"
                ? "ml-auto max-w-[85%] rounded-lg bg-emerald-600 px-3 py-2 text-white"
                : "mr-auto max-w-[85%] rounded-lg bg-zinc-100 px-3 py-2"
            }
          >
            {line.text}
          </li>
        ))}
      </ol>

      {pending && <p className="text-sm text-zinc-500">Thinking…</p>}
      {error && <ErrorBox message={error} />}

      {approval && (
        <section aria-label="Approval needed" className="rounded-lg border border-amber-300 bg-amber-50 p-4">
          <p className="font-medium">{approval.question}</p>
          <ul className="mt-2 list-inside list-disc text-sm">
            {approval.changes.map((change, i) => (
              <li key={i}>
                Plot {String(change.plot_id)} → emitter {String(change.emitter_id)}
              </li>
            ))}
          </ul>
          <div className="mt-3 flex gap-2">
            <button
              type="button"
              onClick={() => decide(true)}
              disabled={pending}
              className="rounded bg-emerald-600 px-3 py-1.5 text-white disabled:opacity-50"
            >
              Approve
            </button>
            <button
              type="button"
              onClick={() => decide(false)}
              disabled={pending}
              className="rounded border border-zinc-400 px-3 py-1.5 disabled:opacity-50"
            >
              Decline
            </button>
          </div>
        </section>
      )}

      <form onSubmit={send} className="flex gap-2">
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          disabled={!!approval || pending}
          placeholder="Ask about your plots"
          aria-label="Message"
          className="flex-1 rounded-lg border px-3 py-2 disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={!!approval || pending || !input.trim()}
          className="rounded-lg bg-zinc-900 px-4 py-2 text-white disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </div>
  );
}
