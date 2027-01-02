"use client";

import { Check as Tick, X } from "lucide-react";
import Link from "next/link";
import { useId, useState } from "react";
import { Prose } from "@/components/blocks";
import { Button, Evidence, Notice } from "@/components/ui";
import { api, message } from "@/lib/api";
import type { Check } from "@/lib/types";

/** One question with one right answer. Afterwards, every option says why it is right or wrong. */
export function Question({
  check,
  project,
  chapter,
  answered,
}: {
  check: Check;
  project: string;
  chapter?: string; // of a test, in which each question counts once
  answered?: (check: Check) => unknown;
}) {
  const [now, setNow] = useState(check);
  const [choice, setChoice] = useState<number | null>(check.given ?? null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const name = useId();
  const done = now.answer !== undefined;

  async function submit() {
    if (choice === null || busy) return;
    setBusy(true);
    setError("");
    try {
      const reply = await api<Check>("POST", `/projects/${project}/checks`, { key: check.key, choice, ...(chapter ? { chapter } : {}) });
      setNow(reply);
      answered?.(reply);
    } catch (problem) {
      setError(message(problem));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div>
      <fieldset disabled={done || busy}>
        <legend className="mb-3 text-lg leading-snug font-semibold">
          <Prose text={now.prompt} />
        </legend>
        {now.code && (
          // biome-ignore lint/a11y/noNoninteractiveTabindex: long code must be scrollable with the keyboard
          <pre tabIndex={0} className="mb-4 overflow-x-auto rounded-box border border-line bg-card p-4 text-[0.8125rem] leading-6">
            {now.code}
          </pre>
        )}
        <div className="grid grid-cols-1 gap-2">
          {now.options.map((option, index) => {
            const right = done && index === now.answer;
            const wrong = done && !right && index === choice;
            return (
              <label
                key={index}
                className={`grid grid-cols-[1.25rem_minmax(0,1fr)] items-start gap-x-3 rounded-lg border px-4 py-3 has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-link ${
                  right
                    ? "border-good/50 bg-good-soft"
                    : wrong
                      ? "border-bad/50 bg-bad-soft"
                      : done
                        ? "border-line bg-card"
                        : choice === index
                          ? "cursor-pointer border-ink bg-marked"
                          : "cursor-pointer border-line bg-card hover:border-soft"
                }`}
              >
                <input type="radio" name={name} checked={choice === index} onChange={() => setChoice(index)} className="sr-only" />
                {right ? (
                  <Tick className="mt-0.5 size-5 text-good" aria-label="Right answer" />
                ) : wrong ? (
                  <X className="mt-0.5 size-5 text-bad" aria-label="Your answer, not right" />
                ) : (
                  <span
                    aria-hidden="true"
                    className={`mt-1 size-4 rounded-full border ${choice === index ? "border-[5px] border-ink" : "border-soft"}`}
                  />
                )}
                <span className="min-w-0 [overflow-wrap:anywhere]">
                  <Prose text={option} />
                  {done && now.reasons?.[index] && (
                    <span className="mt-1 block text-[0.9375rem]">
                      <Prose text={now.reasons[index]} />
                    </span>
                  )}
                </span>
              </label>
            );
          })}
        </div>
      </fieldset>
      {error && (
        <Notice tone="bad" className="mt-3">
          {error}
        </Notice>
      )}
      {done ? (
        <div className="mt-3" aria-live="polite">
          <p>
            <span className={`font-semibold ${now.right ? "text-good" : "text-bad"}`}>{now.right ? "Right." : "Not right."}</span>{" "}
            {now.again && now.again.id !== "" && (
              <>
                This is explained in{" "}
                <Link href={`/projects/${project}/learn/${now.again.id}`} className="text-link underline underline-offset-3">
                  {now.again.title}
                </Link>
                .
              </>
            )}
          </p>
          {!!now.evidence?.length && (
            <div className="mt-3">
              <Evidence places={now.evidence} project={project} most={3} />
            </div>
          )}
          {!chapter && !now.right && (
            <Button
              className="mt-3"
              onClick={() => {
                const { answer, reasons, right, again, evidence, given, ...rest } = now;
                setNow(rest);
                setChoice(null);
              }}
            >
              Try it once more
            </Button>
          )}
        </div>
      ) : (
        <Button look="main" className="mt-4" disabled={choice === null} busy={busy} onClick={submit}>
          Check my answer
        </Button>
      )}
    </div>
  );
}
