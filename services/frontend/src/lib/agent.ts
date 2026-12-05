"use server";

import { postJson, requireEnv, type Result } from "@/lib/api";

export type Approval = {
  question: string;
  changes: Record<string, unknown>[];
};

export type ChatTurn = {
  thread_id: string;
  reply: string | null;
  approval: Approval | null;
};

const SERVICE = "agent-service";

export async function sendMessage(
  farmId: string,
  threadId: string | null,
  message: string,
): Promise<Result<ChatTurn>> {
  return postJson<ChatTurn>(SERVICE, `${requireEnv("AGENT_URL")}/v1/chat`, {
    farm_id: farmId,
    thread_id: threadId,
    message,
  });
}

export async function answerApproval(threadId: string, approved: boolean): Promise<Result<ChatTurn>> {
  return postJson<ChatTurn>(
    SERVICE,
    `${requireEnv("AGENT_URL")}/v1/chat/${encodeURIComponent(threadId)}/approval`,
    { approved },
  );
}
