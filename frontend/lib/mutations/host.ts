// TanStack Query hooks for the host dashboard. Components use these, never lib/api/ directly.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { createParty, getMyParty, listMyParties } from "@/lib/api/host";
import { ApiError } from "@/lib/http";
import type { PartyCreate } from "@/lib/types/party";

export const myPartiesKey = ["host", "parties"] as const;
export const myPartyKey = (partyId: string) => ["host", "parties", partyId] as const;

const noRetryOnClientError = (failureCount: number, error: Error) =>
  !(error instanceof ApiError && error.status < 500) && failureCount < 2;

export function useMyParties() {
  return useQuery({ queryKey: myPartiesKey, queryFn: listMyParties, retry: noRetryOnClientError });
}

// Polls every 10 s while guests can still answer, so new responses show up live.
export function useMyParty(partyId: string) {
  return useQuery({
    queryKey: myPartyKey(partyId),
    queryFn: () => getMyParty(partyId),
    retry: noRetryOnClientError,
    refetchInterval: (query) => (query.state.data?.status === "collecting" ? 10_000 : false),
  });
}

export function useCreateParty() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: PartyCreate) => createParty(body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: myPartiesKey }),
  });
}
