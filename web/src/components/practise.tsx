"use client";

import { useRouter } from "next/navigation";
import { type ReactNode, useState } from "react";
import { Button, Notice } from "@/components/ui";
import { api, message } from "@/lib/api";
import type { Mode } from "@/lib/types";

export type Wish = { mode: Mode; count?: number; skill?: string; about?: string };

/** Starts a practice and opens it. */
export function usePractise(project: string) {
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const router = useRouter();
  async function start(wish: Wish, name = "start") {
    setBusy(name);
    setError("");
    try {
      const { id } = await api<{ id: string }>("POST", `/projects/${project}/practices`, wish);
      router.push(`/practice/${id}`);
    } catch (problem) {
      setError(message(problem));
      setBusy("");
    }
  }
  return { busy, error, start };
}

/** Buttons that ask about exactly this thing. */
export function AskMe({ project, wishes }: { project: string; wishes: { text: ReactNode; wish: Wish }[] }) {
  const { busy, error, start } = usePractise(project);
  return (
    <div className="grid gap-3">
      <div className="flex flex-wrap gap-2">
        {wishes.map(({ text, wish }, index) => (
          <Button
            key={`${wish.mode}${wish.about}`}
            look={index ? "plain" : "main"}
            busy={busy === wish.mode}
            disabled={!!busy}
            onClick={() => start(wish, wish.mode)}
          >
            {text}
          </Button>
        ))}
      </div>
      {error && <Notice tone="warn">{error}</Notice>}
    </div>
  );
}
