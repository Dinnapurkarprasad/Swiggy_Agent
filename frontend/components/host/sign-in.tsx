"use client";

import { Check, FlaskConical, LoaderCircle, ShieldCheck } from "lucide-react";
import * as motion from "motion/react-client";

import { SECONDARY_BUTTON } from "@/components/host/buttons";
import { GoogleButton } from "@/components/host/google-button";
import { InlineError } from "@/components/host/notice";
import { RISE } from "@/components/landing/motion-presets";
import { errorMessage } from "@/lib/errors";
import { useAuthConfig, useDemoLogin, useGoogleLogin } from "@/lib/mutations/auth";

const PERKS = [
  "Guests answer in 30 seconds, no sign-up",
  "Allergies and Jain or halal needs come first",
  "Nothing is ordered until you approve a plan",
] as const;

// Signed-out view of /host.
export function SignIn() {
  const config = useAuthConfig();
  const google = useGoogleLogin();
  const demo = useDemoLogin();
  const error = google.error ?? demo.error;
  const busy = google.isPending || demo.isPending;

  return (
    <motion.section
      {...RISE}
      className="mx-auto grid w-full max-w-[980px] items-center gap-10 py-6 md:grid-cols-[1.1fr_1fr] md:py-14"
    >
      <div>
        <p className="font-mono text-[13px] text-brand">{"// host sign-in"}</p>
        <h1 className="mt-3 text-[38px] leading-[1.03] sm:text-[52px]">
          Plan the party food. Skip the group chat.
        </h1>
        <ul className="mt-7 flex flex-col gap-3">
          {PERKS.map((perk) => (
            <li key={perk} className="flex items-center gap-3 text-[15px] text-muted-foreground">
              <span className="grid size-6 flex-none place-items-center rounded-full bg-ok/15 text-ok">
                <Check className="size-3.5" strokeWidth={2.6} aria-hidden />
              </span>
              {perk}
            </li>
          ))}
        </ul>
      </div>

      <div className="flex flex-col gap-5 rounded-[22px] border border-line bg-panel p-6 sm:p-8">
        <div>
          <h2 className="text-[24px]">Sign in to host</h2>
          <p className="mt-1.5 text-sm text-muted-foreground">
            Your parties and your guests&apos; answers are only visible to you.
          </p>
        </div>

        {config.isPending ? (
          <div className="h-11 w-[280px] animate-pulse rounded-full bg-panel-3" />
        ) : config.isError ? (
          <InlineError>{errorMessage(config.error)}</InlineError>
        ) : (
          <div className="flex flex-col items-start gap-3">
            {config.data.google_client_id ? (
              <GoogleButton
                clientId={config.data.google_client_id}
                onCredential={(credential) => google.mutate(credential)}
              />
            ) : (
              <p className="rounded-xl border border-warn/40 bg-warn/10 px-4 py-3 text-sm text-warn">
                Google sign-in isn&apos;t set up: add GOOGLE_OAUTH_CLIENT_ID to backend/.env.
              </p>
            )}
            {config.data.dev_login && (
              <button
                type="button"
                onClick={() => demo.mutate()}
                disabled={busy}
                className={SECONDARY_BUTTON}
              >
                {demo.isPending ? (
                  <LoaderCircle className="size-4 animate-spin" aria-hidden />
                ) : (
                  <FlaskConical className="size-4 text-brand" aria-hidden />
                )}
                Continue as demo host
              </button>
            )}
          </div>
        )}

        {google.isPending && (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <LoaderCircle className="size-4 animate-spin" aria-hidden /> Signing you in…
          </p>
        )}
        {error && <InlineError>{errorMessage(error)}</InlineError>}

        <p className="flex items-center gap-2 border-t border-line pt-4 font-mono text-xs text-subtle">
          <ShieldCheck className="size-4 text-ok" aria-hidden />
          We only read your name and email from Google.
        </p>
      </div>
    </motion.section>
  );
}
