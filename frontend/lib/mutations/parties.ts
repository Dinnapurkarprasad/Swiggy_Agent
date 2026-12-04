// TanStack Query hooks for the guest link. Components use these, never lib/api/ directly.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { getPublicParty, submitGuestResponse } from "@/lib/api/parties";
import { ApiError } from "@/lib/http";
import type { GuestResponseCreate } from "@/lib/types/guest";

export const publicPartyKey = (partyId: string) => ["parties", partyId, "public"] as const;

export function usePublicParty(partyId: string) {
  return useQuery({
    queryKey: publicPartyKey(partyId),
    queryFn: () => getPublicParty(partyId),
    // A bad or unknown link (404 / 422) won't fix itself, so only retry server/network errors.
    retry: (failureCount, error) =>
      !(error instanceof ApiError && error.status < 500) && failureCount < 1,
  });
}

export function useSubmitGuestResponse(partyId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: GuestResponseCreate) => submitGuestResponse(partyId, body),
    onError: (error) => {
      // 409: the party closed while the guest was filling in the form. Refetch so the page
      // shows the "closed" state.
      if (error instanceof ApiError && error.status === 409) {
        void queryClient.invalidateQueries({ queryKey: publicPartyKey(partyId) });
      }
    },
  });
}
