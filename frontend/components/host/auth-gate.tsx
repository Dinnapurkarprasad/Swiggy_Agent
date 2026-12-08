"use client";

import { CircleAlert } from "lucide-react";

import { SECONDARY_BUTTON } from "@/components/host/buttons";
import { HostShell } from "@/components/host/host-shell";
import { Notice } from "@/components/host/notice";
import { SignIn } from "@/components/host/sign-in";
import { errorMessage } from "@/lib/errors";
import { useMe } from "@/lib/mutations/auth";
import type { User } from "@/lib/types/auth";

// Wraps every host page: shows sign-in when signed out, the page when signed in.
export function AuthGate({ children }: { children: (user: User) => React.ReactNode }) {
  const me = useMe();

  if (me.isPending) {
    return (
      <HostShell>
        <div aria-busy="true" aria-label="Loading" className="flex flex-col gap-4">
          <div className="h-4 w-32 animate-pulse rounded bg-panel-3" />
          <div className="h-10 w-2/3 animate-pulse rounded-lg bg-panel-3" />
          <div className="mt-4 h-40 animate-pulse rounded-[18px] border border-line bg-panel" />
        </div>
      </HostShell>
    );
  }
  if (me.isError) {
    return (
      <HostShell>
        <Notice
          icon={<CircleAlert className="size-5" aria-hidden />}
          tone="danger"
          title="Couldn't check your sign-in."
          text={errorMessage(me.error)}
          action={
            <button type="button" onClick={() => void me.refetch()} className={SECONDARY_BUTTON}>
              Try again
            </button>
          }
        />
      </HostShell>
    );
  }
  if (!me.data) {
    return (
      <HostShell>
        <SignIn />
      </HostShell>
    );
  }
  return <HostShell user={me.data}>{children(me.data)}</HostShell>;
}
