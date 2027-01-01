import { useEffect } from "react";

const CHANNEL = "aljo-session";

/**
 * Call this after signing in or out. Tabs share the session cookie but not their
 * memory, so the other tabs are told to reload.
 *
 * This tab does a full page load instead of a client-side navigation. Next.js
 * keeps visited pages hidden in the DOM, so the password would otherwise stay
 * in the sign-in form, and the last user's data would stay in memory.
 */
export function changeSession(path: "/contacts" | "/login") {
  const channel = new BroadcastChannel(CHANNEL);
  channel.postMessage(null);
  channel.close();
  window.location.replace(path);
}

/** Reloads the page whenever it might belong to a session that has since changed. */
export function useReloadOnSessionChange() {
  useEffect(() => {
    const reload = () => window.location.reload();
    const channel = new BroadcastChannel(CHANNEL);
    channel.addEventListener("message", reload);

    // The Back button can restore a frozen copy of the page from before signing out.
    const handlePageShow = (event: PageTransitionEvent) => {
      if (event.persisted) reload();
    };
    window.addEventListener("pageshow", handlePageShow);

    return () => {
      channel.close();
      window.removeEventListener("pageshow", handlePageShow);
    };
  }, []);
}
