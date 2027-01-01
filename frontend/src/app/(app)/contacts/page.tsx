import type { Metadata } from "next";

import { ContactForm } from "@/features/contacts/contact-form";
import { ContactList } from "@/features/contacts/contact-list";
import { NewContactButton } from "@/features/contacts/new-contact-button";

export const metadata: Metadata = { title: "Contacts" };

export default function ContactsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">Contacts</h1>
        <NewContactButton />
      </div>
      <ContactForm />
      <ContactList />
    </div>
  );
}
