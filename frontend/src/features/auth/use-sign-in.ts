import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { getCurrentUserQueryKey } from "@/lib/api/generated/@tanstack/react-query.gen";
import type { UserRead } from "@/lib/api/generated/types.gen";

/** Returns a function that opens the app for a user who has just signed in. */
export function useSignIn() {
  const queryClient = useQueryClient();
  const router = useRouter();

  return (user: UserRead) => {
    // Another account's data may still be cached from an earlier session.
    queryClient.clear();
    queryClient.setQueryData(getCurrentUserQueryKey(), user);
    router.replace("/contacts");
  };
}
