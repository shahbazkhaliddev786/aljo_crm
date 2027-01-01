"use client";

import type { ReactNode } from "react";
import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { isUnauthorized, toApiError } from "@/lib/api/errors";
import { getCurrentUserQueryKey } from "@/lib/api/generated/@tanstack/react-query.gen";
import { client } from "@/lib/api/generated/client.gen";

client.interceptors.error.use(toApiError);

const [{ _id: currentUserId }] = getCurrentUserQueryKey();

let browserQueryClient: QueryClient | undefined;

function createQueryClient() {
  // If a session ends while the app is open, recheck the user so that AuthGuard redirects.
  function recheckUser(error: unknown) {
    if (isUnauthorized(error)) {
      void queryClient.invalidateQueries({ queryKey: getCurrentUserQueryKey() });
    }
  }

  const queryClient = new QueryClient({
    queryCache: new QueryCache({
      onError: (error, query) => {
        const [key] = query.queryKey as [{ _id?: string }?];
        if (key?._id !== currentUserId) recheckUser(error);
      },
    }),
    mutationCache: new MutationCache({ onError: recheckUser }),
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: (failures, error) => !isUnauthorized(error) && failures < 1,
      },
    },
  });
  return queryClient;
}

function getQueryClient() {
  // Keep server requests isolated and preserve the browser cache across renders.
  if (typeof window === "undefined") return createQueryClient();
  browserQueryClient ??= createQueryClient();
  return browserQueryClient;
}

export function Providers({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={getQueryClient()}>{children}</QueryClientProvider>;
}
