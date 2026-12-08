"use client";

import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { ApiError } from "@/lib/http";
import { meKey } from "@/lib/mutations/auth";

// TanStack Query caches API responses and handles loading/error states and polling.
// One QueryClient per browser tab, created once (useState keeps it across re-renders).
export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => {
    // A 401 from any host call means the login cookie expired: show the sign-in screen.
    const onError = (error: Error) => {
      if (error instanceof ApiError && error.status === 401) client.setQueryData(meKey, null);
    };
    const client: QueryClient = new QueryClient({
      queryCache: new QueryCache({ onError }),
      mutationCache: new MutationCache({ onError }),
      defaultOptions: { queries: { retry: 1, staleTime: 10_000 } },
    });
    return client;
  });
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
