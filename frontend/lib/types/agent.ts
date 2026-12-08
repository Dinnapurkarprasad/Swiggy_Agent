// Agent shapes (backend: app/schemas/agent.py, app/planner/schema.py, app/ordering/schema.py).
// Money is integer paise; format it as ₹ only when displaying.
import type { PartySummary } from "@/lib/types/party";

// Mirrors AgentStatus in app/agent/state.py.
export type AgentStatus =
  | "planning"
  | "no_guests"
  | "needs_address"
  | "no_restaurants"
  | "no_valid_plan"
  | "awaiting_approval"
  | "cancelled"
  | "ordering"
  | "ordered"
  | "partial_failure"
  | "order_failed"
  | "delivered"
  | "tracking_stopped";

// The graph's nodes, in the order they run (app/agent/graph.py).
export type AgentNode =
  | "aggregate_responses"
  | "discover_restaurants"
  | "fetch_menus_and_coupons"
  | "generate_plans"
  | "validate_plans"
  | "host_approval"
  | "place_orders"
  | "track_orders";

export type PlannedItem = {
  menu_item_id: string;
  name: string;
  qty: number;
  is_veg: boolean | null;
  price_paise: number;
  for_guests: string[]; // guest ids: g1, g2...
};

// One Swiggy order = one cart at one restaurant. Totals come from the live cart.
export type PlannedOrder = {
  restaurant_id: string;
  restaurant_name: string;
  items: PlannedItem[];
  coupon_code: string | null;
  item_total_paise: number;
  delivery_paise: number;
  packaging_paise: number;
  taxes_paise: number;
  discount_paise: number;
  to_pay_paise: number; // counts for the ₹1000 cap
  eta_minutes: number | null;
  note_to_restaurant: string | null;
};

export type Plan = {
  label: string;
  orders: PlannedOrder[];
  warnings: string[];
  compromises: string[];
  guest_dishes: Record<string, string[]>; // guest id → dish names
  total_paise: number;
  savings_paise: number;
  delivery_fees_paise: number;
  cost_per_person_paise: number;
};

export type OrderOutcome = "placed" | "failed" | "uncertain" | "skipped";

export type OrderResult = {
  index: number;
  restaurant_id: string;
  restaurant_name: string;
  outcome: OrderOutcome;
  swiggy_order_id: string | null;
  to_pay_paise: number | null;
  for_guests: string[];
  error: string | null;
  recovered_after_error: boolean;
};

export type TrackingUpdate = {
  order_id: string;
  status: string; // CONFIRMED, PREPARING, OUT_FOR_DELIVERY, DELIVERED, CANCELLED...
  title: string;
  subtitle: string;
  eta_text: string | null;
};

export type GuestRef = {
  id: string; // g1, g2...
  name: string;
  headcount: number;
};

// Response of GET /host/parties/{id}/plans (null when the agent hasn't run yet).
export type AgentRun = {
  run_id: string;
  status: AgentStatus | null;
  running: boolean;
  awaiting_decision: boolean;
  current_node: AgentNode | null;
  completed_nodes: AgentNode[];
  attempts: number;
  message: string | null;
  error: string | null;
  host_feedback: string | null;
  summary: PartySummary | null;
  guests: GuestRef[];
  plans: Plan[];
  approved_plan: Plan | null;
  orders: OrderResult[];
  tracking: TrackingUpdate[];
  started_at: string;
  updated_at: string;
};

// Request bodies.
export type GenerateRequest = { address_id: string | null };
export type RegenerateRequest = { feedback: string | null };

// Response of GET /host/swiggy/addresses.
export type Address = { id: string; label: string; line: string };
export type AddressBook = { addresses: Address[]; default_address_id: string | null };
