// TanStack Query hooks for the party agent. Components use these, never lib/api/ directly.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

import {
  approvePlan,
  cancelPlans,
  generatePlans,
  getAddresses,
  getAgentRun,
  regeneratePlans,
} from "@/lib/api/agent";
import { ApiError } from "@/lib/http";
import { myPartiesKey, myPartyKey } from "@/lib/mutations/host";
import type { AgentRun, GenerateRequest } from "@/lib/types/agent";

export const agentRunKey = (partyId: string) => ["host", "parties", partyId, "agent"] as const;

// How often the dashboard checks on a working agent. Tracking moves slower, so it polls less.
const WORKING_POLL_MS = 1_200;
const TRACKING_POLL_MS = 3_000;

function pollInterval(run: AgentRun | null | undefined): number | false {
  if (!run) return false;
  if (run.running) return run.current_node === "track_orders" ? TRACKING_POLL_MS : WORKING_POLL_MS;
  return false;
}

export function useAgentRun(partyId: string) {
  return useQuery({
    queryKey: agentRunKey(partyId),
    queryFn: () => getAgentRun(partyId),
    refetchInterval: (query) => pollInterval(query.state.data),
    refetchIntervalInBackground: true, // keep tracking orders while the tab is hidden
    retry: (count, error) => !(error instanceof ApiError && error.status < 500) && count < 3,
  });
}

// The agent changes the party's status as it goes (planning → plans ready → ordering → done).
// Refresh the party whenever the run's status changes, so the badge and guest link keep up.
export function useSyncPartyWithRun(partyId: string, run: AgentRun | null | undefined) {
  const queryClient = useQueryClient();
  const status = run?.status;
  const running = run?.running;
  useEffect(() => {
    if (status === undefined) return;
    void queryClient.invalidateQueries({ queryKey: myPartyKey(partyId), exact: true });
    void queryClient.invalidateQueries({ queryKey: myPartiesKey, exact: true });
  }, [queryClient, partyId, status, running]);
}

export function useAddresses(enabled: boolean) {
  return useQuery({ queryKey: ["host", "addresses"], queryFn: getAddresses, enabled });
}

// Every action returns the fresh run: put it in the cache (so polling starts at once) and
// refresh the party, whose status the agent changes.
function useAgentAction<TVars>(partyId: string, action: (vars: TVars) => Promise<AgentRun>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: action,
    onSuccess: (run) => {
      queryClient.setQueryData(agentRunKey(partyId), run);
      void queryClient.invalidateQueries({ queryKey: myPartyKey(partyId), exact: true });
      void queryClient.invalidateQueries({ queryKey: myPartiesKey, exact: true });
    },
    onError: (error) => {
      // 409: the run moved on (another tab, or it finished). Show what it is now.
      if (error instanceof ApiError && error.status === 409) {
        void queryClient.invalidateQueries({ queryKey: agentRunKey(partyId) });
      }
    },
  });
}

export function useGeneratePlans(partyId: string) {
  return useAgentAction(partyId, (body: GenerateRequest) => generatePlans(partyId, body));
}

export function useApprovePlan(partyId: string) {
  return useAgentAction(partyId, (planIndex: number) => approvePlan(partyId, planIndex));
}

export function useRegeneratePlans(partyId: string) {
  return useAgentAction(partyId, (feedback: string | null) =>
    regeneratePlans(partyId, { feedback }),
  );
}

export function useCancelPlans(partyId: string) {
  return useAgentAction(partyId, () => cancelPlans(partyId));
}
