"use client";

import { type FormEvent, useState } from "react";
import { useSWRConfig } from "swr";
import { ChangePassword, DeleteAccount } from "@/components/account-forms";
import { SERVICES } from "@/components/ai-permission";
import { TopBar, useMe } from "@/components/session";
import { Button, Card, Dialog, Field, inputLook, Notice, Outside, PageTitle } from "@/components/ui";
import { api, message } from "@/lib/api";

function Ai() {
  const me = useMe();
  const { mutate } = useSWRConfig();
  const [service, setService] = useState("groq");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const chosen = SERVICES[service];
  async function run(work: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await work();
      await mutate("/auth/me");
    } catch (problem) {
      setError(message(problem));
    } finally {
      setBusy(false);
    }
  }
  if (me.ai && me.own_ai) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-4">
        <p>
          <span className="font-medium">{SERVICES[me.ai]?.name ?? me.ai}</span> is set up. The key is stored encrypted and can't be shown
          again, not even by us. It is only used for projects where you allow it.
        </p>
        <Button busy={busy} onClick={() => run(() => api("DELETE", "/ai"))}>
          Remove key
        </Button>
        {error && <Notice tone="bad">{error}</Notice>}
      </div>
    );
  }
  const form = (
    <form
      className="grid max-w-xl gap-5"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const form = event.currentTarget;
        const key = String(new FormData(form).get("key") ?? "");
        run(async () => {
          await api("PUT", "/ai", { service, key });
          form.reset();
        });
      }}
    >
      <Field label="Service">
        {(id) => (
          <select id={id} value={service} onChange={(event) => setService(event.target.value)} className={inputLook}>
            {Object.entries(SERVICES)
              .filter(([name]) => name !== "ollama" || me.ollama)
              .map(([name, one]) => (
                <option key={name} value={name}>
                  {name === "ollama" ? "Local AI on this server (slow, sends nothing outside)" : one.name}
                </option>
              ))}
          </select>
        )}
      </Field>
      {chosen?.keys && (
        <Field
          label="API key"
          hint={
            <>
              Free to get at <Outside href={chosen.keys}>{new URL(chosen.keys).host}</Outside> {chosen.steps}
            </>
          }
        >
          {(id, hint) => (
            <input
              id={id}
              aria-describedby={hint}
              name="key"
              type="password"
              required
              minLength={20}
              maxLength={300}
              autoComplete="off"
              spellCheck={false}
              className={inputLook}
            />
          )}
        </Field>
      )}
      {error && <Notice tone="bad">{error}</Notice>}
      <Button look="main" type="submit" busy={busy} className="justify-self-start">
        Save
      </Button>
    </form>
  );
  if (!me.ai) return form;
  return (
    <div className="grid gap-5">
      <p>
        <span className="font-medium">{SERVICES[me.ai]?.name ?? me.ai}</span> is ready, and you need no key. Allow it for a project, and it
        marks your written answers there. You share it with everybody here, so you have {me.share} requests a day. One answer needs one, and
        each follow-up question one more.
      </p>
      <details>
        <summary className="min-h-10 cursor-pointer text-link underline underline-offset-3">Use a key of my own instead</summary>
        <div className="mt-4">{form}</div>
      </details>
    </div>
  );
}

export default function SettingsPage() {
  const me = useMe();
  const [leaving, setLeaving] = useState(false);
  return (
    <>
      <TopBar />
      <main id="main" className="mx-auto max-w-3xl px-5 py-10">
        <PageTitle title="Settings">You are logged in as {me.name}.</PageTitle>
        <div className="grid gap-6">
          <Card>
            <h2 className="mb-1 text-xl">AI for written answers</h2>
            <p className="mb-5 text-soft">
              Optional. The AI compares your words with facts that CodeTrace has already proven, and asks follow-up questions. Everything
              else works without it.
            </p>
            <Ai />
          </Card>
          <Card>
            <h2 className="mb-5 text-xl">Password</h2>
            <ChangePassword />
          </Card>
          <Card>
            <h2 className="mb-1 text-xl">Where your answers are</h2>
            <p className="text-soft">
              Your answers, marks and projects are saved in the database of CodeTrace, on the computer where it runs. Your browser keeps
              none of them. Nothing goes to an AI unless you allow it for a project. The ZIP file itself is deleted after the import.
            </p>
          </Card>
          <Card>
            <h2 className="mb-1 text-xl">Delete account</h2>
            <p className="mb-5 text-soft">Removes everything that belongs to you. Daily backups keep a copy for up to two more weeks.</p>
            <Button look="danger" onClick={() => setLeaving(true)}>
              Delete my account
            </Button>
            <Dialog open={leaving} onClose={() => setLeaving(false)} title="Delete your account?">
              <DeleteAccount />
            </Dialog>
          </Card>
        </div>
      </main>
    </>
  );
}
