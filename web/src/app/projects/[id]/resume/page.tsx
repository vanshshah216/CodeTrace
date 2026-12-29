"use client";

import { Check, CircleHelp, Hash, X } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useProject } from "@/components/project";
import { Button, inputLook, Notice, PageTitle } from "@/components/ui";
import { api, message } from "@/lib/api";
import type { Claim } from "@/lib/types";

const SIGNS = {
  found: { icon: Check, look: "text-good", word: "Found" },
  missing: { icon: X, look: "text-bad", word: "Not found" },
  unknown: { icon: CircleHelp, look: "text-warn", word: "Not checked" },
  number: { icon: Hash, look: "text-warn", word: "Number" },
};

export default function ResumePage() {
  const { id } = useProject();
  const [claims, setClaims] = useState<Claim[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  async function check(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = new FormData(event.currentTarget).get("text");
    setBusy(true);
    setProblem("");
    try {
      setClaims(await api<Claim[]>("POST", `/projects/${id}/claims`, { text }));
    } catch (fault) {
      setProblem(message(fault));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageTitle title="Resume check">
        Interviewers read your resume line by line and ask about each word. See which claims your code supports before they do.
      </PageTitle>
      <form onSubmit={check} className="max-w-3xl">
        <label htmlFor="claims" className="mb-1.5 block font-medium">
          What your resume says about this project, one claim per line
        </label>
        <textarea
          id="claims"
          name="text"
          required
          rows={6}
          maxLength={5000}
          aria-describedby="claims-hint"
          placeholder={"Built a shop with React, Express and MongoDB\nSecured the API with JWT and cut load times by 40%"}
          className={`${inputLook} resize-y`}
        />
        <p id="claims-hint" className="mt-1.5 mb-4 text-sm text-soft">
          The text is compared on our server and not stored. No AI sees it.
        </p>
        <Button look="main" type="submit" busy={busy}>
          Check my claims
        </Button>
      </form>
      {problem && (
        <Notice tone="bad" className="mt-5">
          {problem}
        </Notice>
      )}
      {claims && (
        <section className="mt-10" aria-live="polite">
          <h2 className="mb-4 text-xl">Line by line</h2>
          <ul className="grid gap-4">
            {claims.map((claim, index) => (
              <li key={index} className="rounded-box border border-line bg-card p-5">
                <p className="font-medium">{claim.line}</p>
                {claim.notes.length ? (
                  <ul className="mt-3 grid gap-2">
                    {claim.notes.map((note) => {
                      const { icon: Icon, look, word } = SIGNS[note.kind];
                      return (
                        <li key={note.name} className="flex items-start gap-3">
                          <Icon className={`mt-1 size-4 shrink-0 ${look}`} aria-label={word} />
                          <span>
                            <span className="font-medium">{note.name}</span> <span className="text-soft">{note.text}</span>
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                ) : (
                  <p className="mt-1.5 text-soft">Nothing here can be compared with code. Have an example ready that shows it.</p>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
