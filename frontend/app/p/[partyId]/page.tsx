import type { Metadata } from "next";
import { Suspense } from "react";

import { GuestPage } from "@/components/p/guest-page";

export const metadata: Metadata = { title: "You're invited" };

// Guest form. Public: guests open the shared link on their phones, no login.
export default function GuestRoute({ params }: PageProps<"/p/[partyId]">) {
  return (
    // params is request-time data, so it is read inside Suspense (Cache Components).
    <Suspense fallback={<div className="min-h-svh bg-ink" />}>
      <GuestPageForParty params={params} />
    </Suspense>
  );
}

async function GuestPageForParty({ params }: { params: PageProps<"/p/[partyId]">["params"] }) {
  const { partyId } = await params;
  return <GuestPage partyId={partyId} />;
}
