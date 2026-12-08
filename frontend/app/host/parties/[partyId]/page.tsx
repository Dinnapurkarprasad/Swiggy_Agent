import type { Metadata } from "next";
import { Suspense } from "react";

import { HostParty } from "@/components/host/party/party-page";

export const metadata: Metadata = { title: "Party dashboard" };

// One party: guest link, answers so far, and the agent (plans → approve → orders).
export default function HostPartyRoute({ params }: PageProps<"/host/parties/[partyId]">) {
  return (
    // params is request-time data, so it is read inside Suspense (Cache Components).
    <Suspense fallback={<div className="min-h-svh bg-ink" />}>
      <PartyRouteBody params={params} />
    </Suspense>
  );
}

async function PartyRouteBody({
  params,
}: {
  params: PageProps<"/host/parties/[partyId]">["params"];
}) {
  const { partyId } = await params;
  return <HostParty partyId={partyId} />;
}
