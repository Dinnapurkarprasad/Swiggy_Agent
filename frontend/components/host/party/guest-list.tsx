"use client";

import { Baby, Heart, Inbox, ShieldAlert } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";

import {
  ALLERGY_LABEL,
  BEVERAGE_LABEL,
  CUISINE_LABEL,
  FOOD_TYPE_LABEL,
  HUNGER_LABEL,
  RESTRICTION_LABEL,
  SPICE_LABEL,
} from "@/components/host/party/labels";
import { Chip } from "@/components/host/party/summary-panel";
import { formatRelative } from "@/lib/format";
import type { GuestResponseOut } from "@/lib/types/guest";
import { cn } from "@/lib/utils";

const VEG_FAMILY = new Set(["pure_veg", "jain", "vegan"]);

// Every guest's answers. Only the host sees these.
export function GuestList({ responses }: { responses: GuestResponseOut[] }) {
  return (
    <section className="flex flex-col gap-4">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-[22px]">Guest answers</h2>
        <span className="font-mono text-[13px] text-subtle">
          {responses.length} {responses.length === 1 ? "answer" : "answers"}
        </span>
      </div>
      {responses.length === 0 ? (
        <div className="flex items-center gap-3 rounded-[18px] border border-dashed border-line-strong p-6 text-sm text-muted-foreground">
          <Inbox className="size-5 flex-none text-subtle" aria-hidden />
          Nobody has answered yet. Share the guest link and answers show up here on their own.
        </div>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          <AnimatePresence initial={false}>
            {responses.map((r, i) => (
              <motion.li
                key={r.id}
                layout
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.35, delay: Math.min(i, 10) * 0.03 }}
              >
                <GuestCard response={r} />
              </motion.li>
            ))}
          </AnimatePresence>
        </ul>
      )}
    </section>
  );
}

function GuestCard({ response: r }: { response: GuestResponseOut }) {
  const veg = VEG_FAMILY.has(r.food_type);
  const extras = [
    r.hunger && HUNGER_LABEL[r.hunger],
    r.beverage && r.beverage !== "none" && BEVERAGE_LABEL[r.beverage],
    r.dessert === true && "Dessert",
  ].filter(Boolean) as string[];

  return (
    <article className="flex h-full flex-col gap-3 rounded-2xl border border-line bg-panel p-4">
      <header className="flex items-start gap-3">
        <span
          aria-hidden
          className="grid size-9 flex-none place-items-center rounded-full bg-panel-3 font-heading text-sm font-semibold text-paper"
        >
          {r.name.trim().charAt(0).toUpperCase()}
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="truncate font-medium text-paper">
            {r.name}
            {r.plus_ones > 0 && <span className="text-subtle"> +{r.plus_ones}</span>}
          </h3>
          <p className="flex items-center gap-1.5 text-[13px] text-muted-foreground">
            <span
              aria-hidden
              className={cn(
                "grid size-3 place-items-center rounded-[3px] border",
                veg ? "border-ok" : r.food_type === "eggetarian" ? "border-warn" : "border-danger",
              )}
            >
              <span
                className={cn(
                  "size-1.5 rounded-full",
                  veg ? "bg-ok" : r.food_type === "eggetarian" ? "bg-warn" : "bg-danger",
                )}
              />
            </span>
            {FOOD_TYPE_LABEL[r.food_type]} · {SPICE_LABEL[r.spice]}
            {r.kids && <Baby className="ml-1 size-3.5 text-subtle" aria-label="Bringing kids" />}
          </p>
        </div>
        <time dateTime={r.created_at} className="flex-none font-mono text-[11px] text-faint">
          {formatRelative(r.created_at)}
        </time>
      </header>

      {(r.allergies.length > 0 || r.other_allergy) && (
        <div className="flex flex-wrap items-center gap-1.5">
          <ShieldAlert className="size-3.5 text-danger" aria-label="Allergies" />
          {r.allergies.map((a) => (
            <Chip key={a} tone="danger">
              {ALLERGY_LABEL[a]}
            </Chip>
          ))}
          {r.other_allergy && <Chip tone="danger">{r.other_allergy}</Chip>}
        </div>
      )}

      {(r.restrictions.length > 0 || r.cuisines.length > 0) && (
        <div className="flex flex-wrap gap-1.5">
          {r.restrictions.map((x) => (
            <Chip key={x}>{RESTRICTION_LABEL[x]}</Chip>
          ))}
          {r.cuisines.map((c) => (
            <Chip key={c} tone="brand">
              {CUISINE_LABEL[c]}
            </Chip>
          ))}
        </div>
      )}

      {(r.fav_dish || extras.length > 0) && (
        <p className="mt-auto flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-line pt-3 text-[13px] text-subtle">
          {r.fav_dish && (
            <span className="flex items-center gap-1 text-paper">
              <Heart className="size-3.5 text-brand" aria-hidden /> {r.fav_dish}
            </span>
          )}
          {extras.map((e) => (
            <span key={e}>· {e}</span>
          ))}
        </p>
      )}
    </article>
  );
}
