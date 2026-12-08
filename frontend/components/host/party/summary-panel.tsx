"use client";

import { Baby, CakeSlice, Flame, ShieldAlert, Users, UtensilsCrossed } from "lucide-react";
import * as motion from "motion/react-client";

import {
  ALLERGY_LABEL,
  CUISINE_LABEL,
  FOOD_TYPE_LABEL,
  RESTRICTION_LABEL,
  SPICE_LABEL,
} from "@/components/host/party/labels";
import { FOOD_TYPES, SPICE_LEVELS } from "@/lib/types/guest";
import type { FoodType } from "@/lib/types/guest";
import type { PartySummary } from "@/lib/types/party";
import { cn } from "@/lib/utils";

// Veg-family greens, eggs amber, non-veg red (the usual veg / non-veg dot colours in India).
const FOOD_TYPE_COLOR: Record<FoodType, string> = {
  pure_veg: "bg-ok",
  jain: "bg-ok/70",
  vegan: "bg-ok/45",
  eggetarian: "bg-warn",
  non_veg: "bg-danger",
};

// What the agent will plan for, at a glance.
export function SummaryPanel({ summary }: { summary: PartySummary }) {
  if (summary.responses === 0) return null;
  const dietTotal = FOOD_TYPES.reduce((n, t) => n + (summary.food_types[t] ?? 0), 0);
  const allergies = Object.entries(summary.allergies).filter(([, n]) => (n ?? 0) > 0);
  const restrictions = Object.entries(summary.restrictions).filter(([, n]) => (n ?? 0) > 0);

  return (
    <section className="flex flex-col gap-5 rounded-[18px] border border-line bg-panel p-5 sm:p-6">
      <h2 className="text-[18px]">Who&apos;s eating</h2>

      <div className="grid grid-cols-3 gap-2">
        <Stat icon={<Users className="size-4" aria-hidden />} value={summary.headcount} label="people" />
        <Stat
          icon={<UtensilsCrossed className="size-4" aria-hidden />}
          value={summary.responses}
          label={summary.responses === 1 ? "answer" : "answers"}
        />
        <Stat icon={<CakeSlice className="size-4" aria-hidden />} value={summary.want_dessert} label="dessert" />
      </div>

      {dietTotal > 0 && (
        <div className="flex flex-col gap-3">
          <div className="flex h-2.5 overflow-hidden rounded-full bg-panel-3">
            {FOOD_TYPES.filter((t) => summary.food_types[t]).map((t, i) => (
              <motion.span
                key={t}
                className={cn("h-full", FOOD_TYPE_COLOR[t])}
                initial={{ width: 0 }}
                animate={{ width: `${((summary.food_types[t] ?? 0) / dietTotal) * 100}%` }}
                transition={{ duration: 0.8, delay: 0.1 + i * 0.08, ease: [0.2, 0.7, 0.2, 1] }}
              />
            ))}
          </div>
          <ul className="flex flex-wrap gap-x-4 gap-y-1.5 text-[13px] text-muted-foreground">
            {FOOD_TYPES.filter((t) => summary.food_types[t]).map((t) => (
              <li key={t} className="flex items-center gap-1.5">
                <span aria-hidden className={cn("size-2 rounded-full", FOOD_TYPE_COLOR[t])} />
                {FOOD_TYPE_LABEL[t]} <span className="text-paper">{summary.food_types[t]}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {(allergies.length > 0 || summary.other_allergies.length > 0) && (
        <Group title="Allergies" icon={<ShieldAlert className="size-4 text-danger" aria-hidden />}>
          {allergies.map(([a, n]) => (
            <Chip key={a} tone="danger">
              {ALLERGY_LABEL[a as keyof typeof ALLERGY_LABEL]} · {n}
            </Chip>
          ))}
          {summary.other_allergies.map((a) => (
            <Chip key={a} tone="danger">
              {a}
            </Chip>
          ))}
        </Group>
      )}

      {restrictions.length > 0 && (
        <Group title="Restrictions">
          {restrictions.map(([r, n]) => (
            <Chip key={r}>
              {RESTRICTION_LABEL[r as keyof typeof RESTRICTION_LABEL]} · {n}
            </Chip>
          ))}
        </Group>
      )}

      {summary.top_cuisines.length > 0 && (
        <Group title="Top cuisines">
          {summary.top_cuisines.map(([c, n]) => (
            <Chip key={c} tone="brand">
              {CUISINE_LABEL[c]} · {n}
            </Chip>
          ))}
        </Group>
      )}

      <Group title="Spice" icon={<Flame className="size-4 text-brand" aria-hidden />}>
        {SPICE_LEVELS.filter((s) => summary.spice[s]).map((s) => (
          <Chip key={s}>
            {SPICE_LABEL[s]} · {summary.spice[s]}
          </Chip>
        ))}
      </Group>

      {summary.with_kids > 0 && (
        <p className="flex items-center gap-2 text-[13px] text-muted-foreground">
          <Baby className="size-4 text-subtle" aria-hidden />
          {summary.with_kids} {summary.with_kids === 1 ? "guest is" : "guests are"} bringing kids.
          The agent keeps some dishes mild.
        </p>
      )}
    </section>
  );
}

function Stat({ icon, value, label }: { icon: React.ReactNode; value: number; label: string }) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border border-line bg-ink px-3 py-2.5">
      <span className="text-subtle">{icon}</span>
      <span className="font-heading text-[22px] leading-none font-semibold text-paper">{value}</span>
      <span className="text-[12px] text-subtle">{label}</span>
    </div>
  );
}

function Group({
  title,
  icon,
  children,
}: {
  title: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-2">
      <h3 className="flex items-center gap-1.5 font-mono text-[12px] text-subtle">
        {icon}
        {title}
      </h3>
      <div className="flex flex-wrap gap-1.5">{children}</div>
    </div>
  );
}

export function Chip({
  tone = "muted",
  children,
}: {
  tone?: "muted" | "danger" | "brand" | "ok";
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[12px] leading-none",
        tone === "muted" && "border-line-strong text-muted-foreground",
        tone === "danger" && "border-danger/40 bg-danger/10 text-danger",
        tone === "brand" && "border-brand/40 text-brand",
        tone === "ok" && "border-ok/40 text-ok",
      )}
    >
      {children}
    </span>
  );
}
