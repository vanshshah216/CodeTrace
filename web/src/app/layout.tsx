import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/instrument-sans";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";
import type { Metadata, Viewport } from "next";
import { headers } from "next/headers";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: { default: "CodeTrace: defend your own code in an interview", template: "%s · CodeTrace" },
  description: "Import a project. CodeTrace asks what an interviewer would ask, and checks each answer against the lines that prove it.",
};
export const viewport: Viewport = { themeColor: [{ media: "(prefers-color-scheme: dark)", color: "#0f1216" }, { color: "#f4f6f8" }] };

export default async function Layout({ children }: { children: ReactNode }) {
  await headers(); // each view is built for its request, because the policy for scripts holds a new number every time
  return (
    <html lang="en">
      <body className="min-h-dvh">
        <a
          href="#main"
          className="sr-only z-50 rounded-lg bg-act px-4 py-2 text-on-act focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
        >
          Skip to the content
        </a>
        {children}
      </body>
    </html>
  );
}
