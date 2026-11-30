import Link from "next/link";

import { Wordmark } from "@/components/landing/wordmark";

export function SiteNav() {
  return (
    <header className="mx-auto flex w-full max-w-[1240px] flex-none flex-wrap items-center justify-between gap-4 px-5 py-6 sm:px-8">
      <Link href="/" aria-label="Dawat home" className="flex items-baseline gap-2.5">
        <Wordmark className="text-[26px]" />
        <span className="rounded border border-line px-1.5 py-0.5 font-mono text-[11px] text-subtle">
          agent
        </span>
      </Link>

      <nav className="flex items-center gap-7 text-sm">
        <a href="#how" className="hidden text-muted-foreground hover:text-white sm:inline">
          How it works
        </a>
        <a href="#plan" className="hidden text-muted-foreground hover:text-white sm:inline">
          Sample plan
        </a>
        <Link
          href="/host"
          className="inline-flex min-h-11 items-center rounded-[10px] bg-paper px-[18px] py-3 font-semibold text-ink transition-colors hover:bg-white"
        >
          Start a party
        </Link>
      </nav>
    </header>
  );
}
