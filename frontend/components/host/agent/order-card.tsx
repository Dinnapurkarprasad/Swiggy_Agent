"use client";

import { ChevronDown, Clock, MessageSquareText, Store, TicketPercent } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";

import { VegMark } from "@/components/host/agent/veg-mark";
import { ORDER_CAP_PAISE, formatRupees, listNames } from "@/lib/format";
import type { PlannedOrder } from "@/lib/types/agent";
import { cn } from "@/lib/utils";

// One restaurant cart in a plan: items (with who they're for), the ₹1000 cap bar, the bill.
export function OrderCard({
  order,
  index,
  names,
  footer,
}: {
  order: PlannedOrder;
  index: number;
  names: Record<string, string>;
  footer?: React.ReactNode;
}) {
  const reduce = useReducedMotion();
  const share = Math.min(order.to_pay_paise / ORDER_CAP_PAISE, 1);
  const tight = share > 0.9;

  return (
    <article className="flex flex-col gap-4 rounded-2xl border border-line bg-ink p-4 sm:p-5">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-mono text-[12px] text-subtle">order {index + 1}</p>
          <h4 className="mt-1 flex items-center gap-2 text-[17px] font-semibold [overflow-wrap:anywhere]">
            <Store className="size-4 flex-none text-brand" aria-hidden />
            {order.restaurant_name}
          </h4>
        </div>
        {order.eta_minutes !== null && (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-line px-2.5 py-1 font-mono text-[12px] text-muted-foreground">
            <Clock className="size-3" aria-hidden /> {order.eta_minutes} min
          </span>
        )}
      </header>

      <div className="flex flex-col gap-1.5">
        <div className="flex justify-between font-mono text-[12px]">
          <span className="text-subtle">Swiggy limit per order</span>
          <span className={tight ? "text-warn" : "text-paper"}>
            {formatRupees(order.to_pay_paise)} / {formatRupees(ORDER_CAP_PAISE)}
          </span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-panel-3">
          <motion.div
            className={cn("h-full rounded-full", tight ? "bg-warn" : "bg-brand")}
            initial={{ width: reduce ? `${share * 100}%` : 0 }}
            animate={{ width: `${share * 100}%` }}
            transition={{ duration: 0.9, delay: 0.1 + index * 0.1, ease: [0.2, 0.7, 0.2, 1] }}
          />
        </div>
      </div>

      <ul className="flex flex-col divide-y divide-line">
        {order.items.map((item) => {
          const who = item.for_guests.map((g) => names[g] ?? g);
          return (
            <li key={item.menu_item_id} className="flex items-start gap-3 py-2.5 first:pt-0 last:pb-0">
              <span className="mt-1">
                <VegMark veg={item.is_veg} />
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-[15px] text-paper">
                  <span className="font-mono text-[13px] text-brand">{item.qty}×</span> {item.name}
                </p>
                {who.length > 0 && (
                  <p className="text-[13px] text-subtle" title={who.join(", ")}>
                    for {listNames(who)}
                  </p>
                )}
              </div>
              <span className="flex-none font-mono text-[13px] text-muted-foreground">
                {formatRupees(item.price_paise * item.qty)}
              </span>
            </li>
          );
        })}
      </ul>

      {(order.coupon_code || order.note_to_restaurant) && (
        <div className="flex flex-wrap gap-2">
          {order.coupon_code && (
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-dashed border-ok/50 px-2.5 py-1 font-mono text-[12px] text-ok">
              <TicketPercent className="size-3.5" aria-hidden />
              {order.coupon_code}
              {order.discount_paise > 0 && <> · −{formatRupees(order.discount_paise)}</>}
            </span>
          )}
          {order.note_to_restaurant && (
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-line px-2.5 py-1 text-[12px] text-muted-foreground">
              <MessageSquareText className="size-3.5" aria-hidden />
              {order.note_to_restaurant}
            </span>
          )}
        </div>
      )}

      <details className="group rounded-xl border border-line px-3.5 py-2.5 text-sm">
        <summary className="flex cursor-pointer list-none items-center justify-between gap-2 text-muted-foreground [&::-webkit-details-marker]:hidden">
          <span>
            Bill · <span className="font-medium text-paper">{formatRupees(order.to_pay_paise)}</span>
          </span>
          <ChevronDown className="size-4 transition-transform group-open:rotate-180" aria-hidden />
        </summary>
        <dl className="mt-3 grid grid-cols-[1fr_auto] gap-x-4 gap-y-1.5 font-mono text-[12px]">
          <BillRow label="Items" paise={order.item_total_paise} />
          <BillRow label="Delivery" paise={order.delivery_paise} />
          <BillRow label="Packaging" paise={order.packaging_paise} />
          <BillRow label="Taxes" paise={order.taxes_paise} />
          {order.discount_paise > 0 && <BillRow label="Coupon" paise={-order.discount_paise} good />}
          <dt className="border-t border-line pt-1.5 text-paper">To pay</dt>
          <dd className="border-t border-line pt-1.5 text-right text-paper">
            {formatRupees(order.to_pay_paise)}
          </dd>
        </dl>
      </details>

      {footer}
    </article>
  );
}

function BillRow({ label, paise, good }: { label: string; paise: number; good?: boolean }) {
  return (
    <>
      <dt className="text-subtle">{label}</dt>
      <dd className={cn("text-right", good ? "text-ok" : "text-muted-foreground")}>
        {paise < 0 ? `−${formatRupees(-paise)}` : formatRupees(paise)}
      </dd>
    </>
  );
}
