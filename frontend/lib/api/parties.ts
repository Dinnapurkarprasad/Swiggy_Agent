// Pure API calls for the public guest-link routes (backend: app/api/parties.py). No React here.
import { request } from "@/lib/http";
import type { GuestResponseCreate, GuestResponseCreated } from "@/lib/types/guest";
import type { PartyPublic } from "@/lib/types/party";

// GET /parties/{id}: party info shown on the guest form. No login.
export function getPublicParty(partyId: string): Promise<PartyPublic> {
  return request<PartyPublic>(`/parties/${encodeURIComponent(partyId)}`);
}

// POST /parties/{id}/responses: a guest submits the form. No login.
// 409 = the party stopped taking responses, 404 = unknown party, 422 = invalid body.
export function submitGuestResponse(
  partyId: string,
  body: GuestResponseCreate,
): Promise<GuestResponseCreated> {
  return request<GuestResponseCreated>(`/parties/${encodeURIComponent(partyId)}/responses`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}
