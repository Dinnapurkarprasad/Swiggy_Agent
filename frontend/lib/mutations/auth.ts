// TanStack Query hooks for host sign-in. Components use these, never lib/api/ directly.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { getAuthConfig, getMe, loginAsDemoHost, loginWithGoogle, logout } from "@/lib/api/auth";
import { ApiError } from "@/lib/http";

export const meKey = ["auth", "me"] as const;

// The signed-in host, or null when signed out (401 is an answer, not an error).
export function useMe() {
  return useQuery({
    queryKey: meKey,
    queryFn: async () => {
      try {
        return await getMe();
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null;
        throw error;
      }
    },
    staleTime: 60_000,
  });
}

export function useAuthConfig() {
  return useQuery({ queryKey: ["auth", "config"], queryFn: getAuthConfig, staleTime: Infinity });
}

export function useGoogleLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: loginWithGoogle,
    onSuccess: (user) => queryClient.setQueryData(meKey, user),
  });
}

export function useDemoLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: loginAsDemoHost,
    onSuccess: (user) => queryClient.setQueryData(meKey, user),
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: logout,
    onSuccess: () => {
      // Drop every cached host page so the next user can't see them.
      queryClient.removeQueries({ queryKey: ["host"] });
      queryClient.setQueryData(meKey, null);
    },
  });
}
