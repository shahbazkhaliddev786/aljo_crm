"use client";

import { type ReactNode, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { useReloadOnSessionChange } from "@/features/auth/session";
import { getErrorMessage, isUnauthorized } from "@/lib/api/errors";
import { getCurrentUserOptions } from "@/lib/api/generated/@tanstack/react-query.gen";

/**
 * Sends visitors who aren't signed in to the login page. This is only for
 * convenience: the API checks the session on every request.
 */
export function AuthGuard({ children }: { children: ReactNode }) {
  const router = useRouter();
  const { data: user, error, refetch } = useQuery(getCurrentUserOptions());
  const isSignedOut = isUnauthorized(error);
  useReloadOnSessionChange();

  useEffect(() => {
    if (isSignedOut) router.replace("/login");
  }, [isSignedOut, router]);

  if (user && !isSignedOut) return children;
  if (error && !isSignedOut) {
    return (
      <div role="alert" className="m-auto space-y-3 p-4 text-center text-sm">
        <p>Couldn’t load your account. {getErrorMessage(error)}</p>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          Try again
        </Button>
      </div>
    );
  }
  return <p className="m-auto text-sm text-muted-foreground">Loading…</p>;
}
