"use client";

import type { SubmitEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getErrorMessage } from "@/lib/api/errors";
import {
  createContactMutation,
  listContactsQueryKey,
} from "@/lib/api/generated/@tanstack/react-query.gen";
import { useUiStore } from "@/stores/ui-store";

const FIELDS = [
  { name: "first_name", label: "First name", type: "text", required: true, maxLength: 100 },
  { name: "last_name", label: "Last name", type: "text", required: true, maxLength: 100 },
  { name: "email", label: "Email", type: "email", required: true, maxLength: 320 },
  { name: "phone", label: "Phone", type: "tel", required: false, maxLength: 50 },
  { name: "company", label: "Company", type: "text", required: false, maxLength: 200 },
] as const;

export function ContactForm() {
  const isOpen = useUiStore((state) => state.isContactFormOpen);
  return isOpen ? <ContactFormCard /> : null;
}

function ContactFormCard() {
  const setOpen = useUiStore((state) => state.setContactFormOpen);
  const queryClient = useQueryClient();
  const createContact = useMutation({
    ...createContactMutation(),
    onSuccess: async () => {
      setOpen(false);
      await queryClient.invalidateQueries({ queryKey: listContactsQueryKey() });
    },
  });

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: (typeof FIELDS)[number]["name"]) => String(form.get(name) ?? "").trim();

    createContact.mutate({
      body: {
        first_name: text("first_name"),
        last_name: text("last_name"),
        email: text("email"),
        phone: text("phone") || null,
        company: text("company") || null,
      },
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New contact</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            {FIELDS.map(({ name, label, ...input }) => (
              <div key={name} className="space-y-2">
                <Label htmlFor={name}>{label}</Label>
                <Input id={name} name={name} {...input} />
              </div>
            ))}
          </div>
          {createContact.isError && (
            <p role="alert" className="text-sm text-destructive">
              {getErrorMessage(createContact.error)}
            </p>
          )}
          <div className="flex gap-2">
            <Button type="submit" disabled={createContact.isPending}>
              {createContact.isPending ? "Saving…" : "Save contact"}
            </Button>
            <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
