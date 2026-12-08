// Pure API calls that drive the party agent (backend: app/api/agent.py). No React here.
import { request } from "@/lib/http";
import type {
  AddressBook,
  AgentRun,
  GenerateRequest,
  RegenerateRequest,
} from "@/lib/types/agent";

const base = (partyId: string) => `/host/parties/${encodeURIComponent(partyId)}/plans`;

// GET /host/swiggy/addresses: where the food can be delivered.
export function getAddresses(): Promise<AddressBook> {
  return request<AddressBook>("/host/swiggy/addresses");
}

// GET /host/parties/{id}/plans: progress, plans, orders. null = the agent hasn't run.
export function getAgentRun(partyId: string): Promise<AgentRun | null> {
  return request<AgentRun | null>(base(partyId));
}

// POST /host/parties/{id}/plans/generate: start the agent in the background.
// 409 = already running or no responses yet, 503 = LLM not configured.
export function generatePlans(partyId: string, body: GenerateRequest): Promise<AgentRun> {
  return request<AgentRun>(`${base(partyId)}/generate`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

// POST /host/parties/{id}/plans/{index}/approve: the host's go-ahead. Orders get placed.
export function approvePlan(partyId: string, planIndex: number): Promise<AgentRun> {
  return request<AgentRun>(`${base(partyId)}/${planIndex}/approve`, { method: "POST" });
}

// POST /host/parties/{id}/plans/regenerate: new plans, with the host's feedback.
export function regeneratePlans(partyId: string, body: RegenerateRequest): Promise<AgentRun> {
  return request<AgentRun>(`${base(partyId)}/regenerate`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

// POST /host/parties/{id}/plans/cancel: stop without ordering.
export function cancelPlans(partyId: string): Promise<AgentRun> {
  return request<AgentRun>(`${base(partyId)}/cancel`, { method: "POST" });
}
