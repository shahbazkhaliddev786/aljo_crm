"use client";

import { useMutation, useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { changeSession } from "@/features/auth/session";
import {
  getCurrentUserOptions,
  logoutMutation,
} from "@/lib/api/generated/@tanstack/react-query.gen";

export function UserMenu() {
  const { data: user } = useQuery(getCurrentUserOptions());
  const logout = useMutation({
    ...logoutMutation(),
    onSuccess: () => changeSession("/login"),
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
