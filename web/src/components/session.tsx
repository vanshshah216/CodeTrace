"use client";

import { LogOut, Settings } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { createContext, type ReactNode, useContext, useEffect, useState } from "react";
import { useSWRConfig } from "swr";
import { Brand } from "@/components/brand";
import { Notice, Waiting } from "@/components/ui";
import { ApiError, api, useApi } from "@/lib/api";
import type { Me } from "@/lib/types";

const Session = createContext<Me | null>(null);

export function useMe(): Me {
  const me = useContext(Session);
  if (!me) throw new Error("This page needs a login.");
  return me;
}

/** Everything inside is only for people who are logged in. The API checks this again for every request. */
export function Private({ children }: { children: ReactNode }) {
  const { data: me, error, mutate } = useApi<Me>("/auth/me");
  const router = useRouter();
  const out = error?.status === 401;
  useEffect(() => {
    if (out) router.replace(`/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`);
  }, [out, router]);
  if (!me || out) {
    return (
      <main className="mx-auto max-w-5xl px-5 py-16">
        <Waiting error={out ? undefined : error} retry={() => mutate()} />
      </main>
    );
  }
  return <Session.Provider value={me}>{children}</Session.Provider>;
}

export function TopBar({ children }: { children?: ReactNode }) {
  const me = useMe();
  const router = useRouter();
  const { mutate } = useSWRConfig();
  const [stuck, setStuck] = useState(false);
  async function leave() {
    try {
      await api("POST", "/auth/logout");
    } catch (error) {
      // Whoever leaves a shared computer must know that the login still works.
      if (!(error instanceof ApiError && error.status === 401)) return setStuck(true);
    }
    await mutate(() => true, undefined, { revalidate: false }); // nothing of this account stays in memory
    router.replace("/");
  }
  return (
    <header className="sticky top-0 z-20 border-b border-line bg-page/95 backdrop-blur-sm">
      <div className="flex min-h-14 items-center gap-3 px-4 sm:px-6">
        {children}
        <Brand href="/projects" />
        <nav aria-label="Account" className="ml-auto flex items-center gap-1">
          <span className="mr-2 hidden max-w-40 truncate text-sm text-soft sm:block">{me.name}</span>
          <Link
            href="/settings"
            aria-label="Settings"
            className="grid size-10 place-items-center rounded-lg text-soft hover:bg-sunk hover:text-ink"
          >
            <Settings className="size-5" aria-hidden />
          </Link>
          <button
            type="button"
            onClick={leave}
            aria-label="Log out"
            className="grid size-10 place-items-center rounded-lg text-soft hover:bg-sunk hover:text-ink"
          >
            <LogOut className="size-5" aria-hidden />
          </button>
        </nav>
      </div>
      {stuck && (
        <Notice tone="bad" className="mx-4 mb-3 sm:mx-6">
          You are still logged in, because CodeTrace couldn't be reached. Please try again.
        </Notice>
      )}
    </header>
  );
}
