import { create } from "zustand";

/** UI state shared between components. Data from the API belongs in TanStack Query. */
type UiState = {
  isContactFormOpen: boolean;
  setContactFormOpen: (open: boolean) => void;
};

export const useUiStore = create<UiState>()((set) => ({
  isContactFormOpen: false,
  setContactFormOpen: (open) => set({ isContactFormOpen: open }),
}));
