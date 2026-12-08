// Party shapes (backend: app/schemas/party.py).
import type {
  Allergy,
  Beverage,
  Cuisine,
  FoodType,
  GuestResponseOut,
  HungerLevel,
  Restriction,
  SpiceLevel,
} from "@/lib/types/guest";

// Response of GET /parties/{id}: what anyone with the guest link may see.
// Datetimes arrive as ISO 8601 strings with a timezone.
export type PartyPublic = {
  id: string;
  name: string;
  party_at: string;
  rsvp_deadline: string | null;
  accepting_responses: boolean;
};

// ── Host side (backend: app/schemas/party.py, app/api/host.py) ──────────────────────────
// Mirrors PartyStatus in app/models/enums.py.
export type PartyStatus =
  | "collecting"
  | "planning"
  | "awaiting_approval"
  | "ordering"
  | "done"
  | "cancelled";

// Request body of POST /parties. Money is integer paise.
export type PartyCreate = {
  name: string;
  party_at: string; // ISO 8601 with timezone
  budget_per_person_paise: number | null;
  rsvp_deadline: string | null;
};

// Response of POST /parties.
export type PartyCreated = {
  id: string;
  name: string;
  party_at: string;
  status: PartyStatus;
  guest_url: string;
};

// One row of GET /host/parties.
export type PartyListItem = {
  id: string;
  name: string;
  party_at: string;
  status: PartyStatus;
  response_count: number;
  guest_url: string;
};

// Totals across the guests' answers. Plus-ones only add to headcount.
export type PartySummary = {
  responses: number;
  headcount: number;
  with_kids: number;
  food_types: Partial<Record<FoodType, number>>;
  restrictions: Partial<Record<Restriction, number>>;
  allergies: Partial<Record<Allergy, number>>;
  other_allergies: string[];
  spice: Partial<Record<SpiceLevel, number>>;
  top_cuisines: [Cuisine, number][];
  hunger: Partial<Record<HungerLevel, number>>;
  beverages: Partial<Record<Beverage, number>>;
  want_dessert: number;
};

// Response of GET /host/parties/{id}.
export type PartyDetail = {
  id: string;
  name: string;
  party_at: string;
  rsvp_deadline: string | null;
  budget_per_person_paise: number | null;
  status: PartyStatus;
  guest_url: string;
  summary: PartySummary;
  responses: GuestResponseOut[];
};
