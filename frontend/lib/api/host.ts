// Pure API calls for the host dashboard (backend: app/api/parties.py, app/api/host.py).
// No React here. All of these need the login cookie.
import { request } from "@/lib/http";
import type {
  PartyCreate,
  PartyCreated,
  PartyDetail,
  PartyListItem,
} from "@/lib/types/party";

// GET /host/parties: the signed-in host's parties, newest party date first.
export function listMyParties(): Promise<PartyListItem[]> {
  return request<PartyListItem[]>("/host/parties");
}

// GET /host/parties/{id}: responses and summary. 404 = not found or not this host's.
export function getMyParty(partyId: string): Promise<PartyDetail> {
  return request<PartyDetail>(`/host/parties/${encodeURIComponent(partyId)}`);
}

// POST /parties: create a party, returns the guest link.
export function createParty(body: PartyCreate): Promise<PartyCreated> {
  return request<PartyCreated>("/parties", { method: "POST", body: JSON.stringify(body) });
}
