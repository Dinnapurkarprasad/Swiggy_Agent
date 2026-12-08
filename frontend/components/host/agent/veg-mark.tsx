import { cn } from "@/lib/utils";

// The square veg / non-veg mark used on Indian menus. null = the menu doesn't say.
export function VegMark({ veg }: { veg: boolean | null }) {
  const label = veg === null ? "Veg status unknown" : veg ? "Veg" : "Non-veg";
  return (
    <span
      role="img"
      aria-label={label}
      title={label}
      className={cn(
        "grid size-3.5 flex-none place-items-center rounded-[3px] border",
        veg === null ? "border-subtle" : veg ? "border-ok" : "border-danger",
      )}
    >
      <span
        className={cn(
          "size-1.5 rounded-full",
          veg === null ? "bg-subtle" : veg ? "bg-ok" : "bg-danger",
        )}
      />
    </span>
  );
}
