import * as motion from "motion/react-client";

const LINKS = [
  { href: "#how", label: "How it works" },
  { href: "#plan", label: "Sample plan" },
  { href: "#safety", label: "Safety" },
] as const;

export function SiteFooter() {
  return (
    <footer className="mt-10 border-t border-panel-3">
      <div className="mx-auto flex max-w-[1240px] flex-wrap justify-between gap-8 px-5 pt-14 sm:px-8">
        <div className="flex max-w-[360px] flex-col gap-2.5">
          <span className="font-mono text-xs text-brand">{"// made for people who host"}</span>
          <p className="text-[15px] leading-[1.6] text-muted-foreground">
            Orders are placed on your own Swiggy account, and only after you approve.
          </p>
        </div>
        <nav aria-label="Footer" className="flex flex-wrap gap-7 text-sm">
          {LINKS.map((l) => (
            <a key={l.href} href={l.href} className="text-muted-foreground hover:text-white">
              {l.label}
            </a>
          ))}
        </nav>
      </div>

      {/* Giant outlined wordmark (decorative). */}
      <div aria-hidden className="mx-auto max-w-[1240px] overflow-hidden px-5 pt-6 sm:px-8">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8, ease: [0.2, 0.7, 0.2, 1] }}
          className="whitespace-nowrap font-heading text-[28vw] font-bold leading-[0.82] tracking-[-0.06em] text-transparent [-webkit-text-stroke:1.5px_#3a3833] lg:text-[220px]"
        >
          dawat<span className="text-brand [-webkit-text-stroke:0]">.</span>
        </motion.div>
      </div>

      <div className="border-t border-panel-3">
        <div className="mx-auto flex max-w-[1240px] flex-wrap justify-between gap-4 px-5 py-[22px] text-[13px] text-subtle sm:px-8">
          <span className="font-medium text-paper">© Prasad Dinnapurkar 2026</span>
          <span className="font-mono">aggregate → plan → validate → you approve</span>
        </div>
      </div>
    </footer>
  );
}
