import Link from "next/link";

import { AuthGuard } from "@/features/auth/auth-guard";
import { UserMenu } from "@/features/auth/user-menu";

export default function AppLayout({ children }: LayoutProps<"/">) {
  return (
    <AuthGuard>
      <header className="border-b">
        <nav className="mx-auto flex h-14 w-full max-w-5xl items-center gap-6 px-4">
          <Link href="/contacts" className="font-semibold">
            Aljo CRM
          </Link>
          <Link href="/contacts" className="text-sm text-muted-foreground hover:text-foreground">
            Contacts
          </Link>
          <UserMenu />
        </nav>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">{children}</main>
    </AuthGuard>
  );
}
