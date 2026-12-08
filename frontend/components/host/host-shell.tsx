"use client";

import { LoaderCircle, LogOut } from "lucide-react";
import Link from "next/link";

import { GHOST_BUTTON } from "@/components/host/buttons";
import { Wordmark } from "@/components/landing/wordmark";
import { useLogout } from "@/lib/mutations/auth";
import type { User } from "@/lib/types/auth";

// Page chrome for every host page: wordmark, who is signed in, sign out.
export function HostShell({ user, children }: { user?: User | null; children: React.ReactNode }) {
  return (
    <div className="flex min-h-svh flex-col bg-ink text-paper">
      <header className="sticky top-0 z-20 border-b border-line/60 bg-ink/85 backdrop-blur">
        <div className="mx-auto flex w-full max-w-[1120px] items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <Link href="/host" aria-label="Your parties" className="flex items-baseline gap-2.5">
            <Wordmark className="text-[24px]" />
            <span className="rounded border border-line px-1.5 py-0.5 font-mono text-[11px] text-subtle">
              host
            </span>
          </Link>
          {user && <UserMenu user={user} />}
        </div>
      </header>
      <main className="mx-auto flex w-full max-w-[1120px] flex-1 flex-col gap-8 px-5 pb-20 pt-8 sm:px-8 sm:pt-10">
        {children}
      </main>
    </div>
  );
}

function UserMenu({ user }: { user: User }) {
  const logout = useLogout();
  const name = user.name ?? user.email;
  return (
    <div className="flex items-center gap-2">
      <span
        aria-hidden
        className="grid size-8 place-items-center rounded-full bg-panel-3 font-heading text-sm font-semibold text-brand"
      >
        {name.slice(0, 1).toUpperCase()}
      </span>
      <span className="hidden max-w-[180px] truncate text-sm text-muted-foreground sm:inline">
        {name}
      </span>
      <button
        type="button"
        onClick={() => logout.mutate()}
        disabled={logout.isPending}
        className={GHOST_BUTTON}
        aria-label="Sign out"
      >
        {logout.isPending ? (
          <LoaderCircle className="size-4 animate-spin" aria-hidden />
        ) : (
          <LogOut className="size-4" aria-hidden />
        )}
        <span className="hidden sm:inline">Sign out</span>
      </button>
    </div>
  );
}
