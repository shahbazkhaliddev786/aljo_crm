"use client";

import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/lib/api/errors";
import { listContactsOptions } from "@/lib/api/generated/@tanstack/react-query.gen";

const PAGE_SIZE = 20;

export function ContactList() {
  const [offset, setOffset] = useState(0);
  const { data, error, isPending, refetch } = useQuery({
    ...listContactsOptions({ query: { limit: PAGE_SIZE, offset } }),
    placeholderData: keepPreviousData,
  });

  if (isPending) return <p className="text-sm text-muted-foreground">Loading contacts…</p>;
  if (!data) {
    return (
      <div role="alert" className="space-y-3 text-sm">
        <p>Couldn’t load contacts. {getErrorMessage(error)}</p>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          Try again
        </Button>
      </div>
    );
  }
  if (data.total === 0) {
    return (
      <p className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
        No contacts yet. Add your first one to get started.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="overflow-x-auto rounded-xl border">
        <table className="w-full text-left text-sm">
          <thead className="border-b bg-muted/50 text-muted-foreground">
            <tr>
              {["Name", "Email", "Company", "Phone"].map((heading) => (
                <th key={heading} scope="col" className="px-4 py-3 font-medium">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y">
            {data.items.map((contact) => (
              <tr key={contact.id}>
                <td className="px-4 py-3 font-medium">
                  {contact.first_name} {contact.last_name}
                </td>
                <td className="px-4 py-3">{contact.email}</td>
                <td className="px-4 py-3">{contact.company ?? "—"}</td>
                <td className="px-4 py-3">{contact.phone ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>
          {data.offset + 1}–{data.offset + data.items.length} of {data.total}
        </span>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={offset + PAGE_SIZE >= data.total}
            onClick={() => setOffset(offset + PAGE_SIZE)}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}
