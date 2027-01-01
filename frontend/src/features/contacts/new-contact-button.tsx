"use client";

import { Plus } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useUiStore } from "@/stores/ui-store";

export function NewContactButton() {
  const isOpen = useUiStore((state) => state.isContactFormOpen);
  const setOpen = useUiStore((state) => state.setContactFormOpen);

  return (
    <Button disabled={isOpen} onClick={() => setOpen(true)}>
      <Plus /> New contact
    </Button>
  );
}
