"use client";

import Script from "next/script";
import { useEffect, useRef, useState } from "react";

import type { GoogleCredentialResponse } from "@/lib/types/google-identity";

// Google's own "Sign in with Google" button (Google Identity Services). Google draws it in
// an iframe; we only receive the ID token in `onCredential`.
export function GoogleButton({
  clientId,
  onCredential,
}: {
  clientId: string;
  onCredential: (credential: string) => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  const callback = useRef(onCredential);
  const [scriptReady, setScriptReady] = useState(
    () => typeof window !== "undefined" && Boolean(window.google?.accounts),
  );

  useEffect(() => {
    callback.current = onCredential;
  }, [onCredential]);

  useEffect(() => {
    const google = window.google;
    if (!scriptReady || !google || !container.current) return;
    google.accounts.id.initialize({
      client_id: clientId,
      callback: (response: GoogleCredentialResponse) => callback.current(response.credential),
    });
    google.accounts.id.renderButton(container.current, {
      theme: "filled_black",
      size: "large",
      shape: "pill",
      text: "continue_with",
      width: 280,
    });
  }, [clientId, scriptReady]);

  return (
    <>
      <Script
        src="https://accounts.google.com/gsi/client"
        strategy="afterInteractive"
        onReady={() => setScriptReady(true)}
      />
      <div ref={container} className="flex min-h-11 items-center">
        {!scriptReady && <div className="h-11 w-[280px] animate-pulse rounded-full bg-panel-3" />}
      </div>
    </>
  );
}
