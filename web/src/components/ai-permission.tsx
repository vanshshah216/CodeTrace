"use client";

import Link from "next/link";
import { useState } from "react";
import { useProject } from "@/components/project";
import { useMe } from "@/components/session";
import { Button, Dialog, Notice } from "@/components/ui";
import { api, message } from "@/lib/api";

export const SERVICES: Record<string, { name: string; keys: string; steps: string }> = {
  groq: { name: "Groq", keys: "https://console.groq.com/keys", steps: "Sign in, open “API Keys”, then “Create API Key”." },
  gemini: { name: "Google Gemini", keys: "https://aistudio.google.com/apikey", steps: "Sign in, then “Create API key”." },
  openrouter: { name: "OpenRouter", keys: "https://openrouter.ai/settings/keys", steps: "Sign in, then “Create Key”." },
  ollama: { name: "The AI on this server", keys: "", steps: "" },
};

/** An AI may only see parts of a project if its owner says so, for each project. */
export function AiPermission() {
  const project = useProject();
  const me = useMe();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const local = me.ai === "ollama";
  const service = me.ai ? (SERVICES[me.ai]?.name ?? me.ai) : "";
  async function set(allowed: boolean) {
    setBusy(true);
    setError("");
    try {
      await api("PATCH", `/projects/${project.id}`, { ai_allowed: allowed });
      project.refresh();
      setOpen(false);
    } catch (problem) {
      setError(message(problem));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div className="max-w-2xl">
        <h2 className="text-xl">AI for this project: {project.ai_allowed && me.ai ? "on" : "off"}</h2>
        <p className="mt-1 text-soft">
          {!me.ai
            ? "Without an AI you compare your written answers with the facts yourself. With your own free key, an AI does it and asks follow-up questions."
            : project.ai_allowed
              ? `${service} compares your written answers with the proven facts. It gets no complete files.`
              : me.own_ai
                ? `${service} is set up, but may not see anything of this project yet.`
                : `${service} is ready, and you need no key. It compares your written answers with the proven facts and asks follow-up questions. It sees nothing of this project until you allow it.`}
        </p>
      </div>
      {!me.ai ? (
        <Link href="/settings" className="inline-flex min-h-10 items-center text-link underline underline-offset-3">
          Set up an AI
        </Link>
      ) : project.ai_allowed ? (
        <Button busy={busy} onClick={() => set(false)}>
          Turn off
        </Button>
      ) : (
        <Button onClick={() => setOpen(true)}>Allow AI</Button>
      )}
      {error && !open && <Notice tone="bad">{error}</Notice>}
      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title={local ? `Let an AI see parts of ${project.name}?` : `Send parts of ${project.name} to ${service}?`}
      >
        <div className="grid gap-4">
          <div>
            <p className="font-medium">It gets this for each written answer:</p>
            <ul className="mt-1.5 list-disc pl-5">
              <li>the question and your answer</li>
              <li>the facts about it, with names of functions, routes and tables</li>
              <li>the lines of code around the question, at most 8,000 characters, if you ask for an explanation</li>
            </ul>
          </div>
          <p>It never gets complete files, your name, or passwords and keys found in the code.</p>
          <p className="text-soft">
            {local
              ? "This AI runs on the same server as CodeTrace. Nothing goes to another company."
              : "Free services may use what they get to improve their models. Don't allow it for code that isn't yours to share, such as code from an employer."}
          </p>
          {error && <Notice tone="bad">{error}</Notice>}
          <div className="flex justify-end gap-3">
            <Button onClick={() => setOpen(false)}>Not now</Button>
            <Button look="main" busy={busy} onClick={() => set(true)}>
              Allow for this project
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
