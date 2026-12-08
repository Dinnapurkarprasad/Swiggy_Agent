import type { Metadata } from "next";

import { HostHome } from "@/components/host/parties-page";

export const metadata: Metadata = { title: "Your parties" };

// Host dashboard: Google sign-in, then the host's own parties.
export default function HostRoute() {
  return <HostHome />;
}
