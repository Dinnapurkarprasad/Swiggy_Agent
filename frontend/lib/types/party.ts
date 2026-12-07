// Party shapes (backend: app/schemas/party.py).

// Response of GET /parties/{id}: what anyone with the guest link may see.
// Datetimes arrive as ISO 8601 strings with a timezone.
export type PartyPublic = {
  id: string;
  name: string;
  party_at: string;
  rsvp_deadline: string | null;
  accepting_responses: boolean;
};
