import type { ReactNode } from "react";
import { Brand } from "@/components/brand";

export default function AccountLayout({ children }: { children: ReactNode }) {
  return (
    <div className="mx-auto grid min-h-dvh max-w-md grid-rows-[auto_1fr_auto] px-5 py-6">
      <Brand />
      <main id="main" className="self-center py-10">
        {children}
      </main>
    </div>
  );
}
