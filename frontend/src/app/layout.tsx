import type { Metadata } from "next";
import { Geist } from "next/font/google";
import Link from "next/link";

import { Providers } from "./providers";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: "Aljo CRM", template: "%s | Aljo CRM" },
  description: "An AI-native CRM.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <header className="border-b">
          <nav className="mx-auto flex h-14 w-full max-w-5xl items-center gap-6 px-4">
            <Link href="/contacts" className="font-semibold">
              Aljo CRM
            </Link>
            <Link href="/contacts" className="text-sm text-muted-foreground hover:text-foreground">
              Contacts
            </Link>
          </nav>
        </header>
        <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
          <Providers>{children}</Providers>
        </main>
      </body>
    </html>
  );
}
