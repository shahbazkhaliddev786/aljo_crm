"use client";

import { useMutation, useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import {
  getCurrentUserOptions,
  logoutMutation,
} from "@/lib/api/generated/@tanstack/react-query.gen";

export function UserMenu() {
  const { data: user } = useQuery(getCurrentUserOptions());
  const logout = useMutation({
    ...logoutMutation(),
    // A full page load clears everything held in memory for this user.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    onSuccess: () => window.location.assign("/login"),
  });

  return (
    <div className="ml-auto flex items-center gap-3 text-sm">
      {logout.isError ? (
        <span role="alert" className="text-destructive">
          Couldn’t sign out. Try again.
        </span>
      ) : (
        <span className="hidden text-muted-foreground sm:inline">{user?.name}</span>
      )}
      <Button
        variant="outline"
        size="sm"
        disabled={logout.isPending}
        onClick={() => logout.mutate({})}
      >
        Sign out
      </Button>
    </div>
  );
}
