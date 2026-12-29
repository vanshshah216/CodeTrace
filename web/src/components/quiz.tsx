"use client";

import { Check, X } from "lucide-react";
import { useEffect, useEffectEvent, useState } from "react";
import { Disagree } from "@/components/feedback";
import { Button, Evidence, Notice, Rich } from "@/components/ui";
import { api, message } from "@/lib/api";
import type { Answer } from "@/lib/types";

const LETTERS = "ABCDEFGHIJ";
const HOW = {
  single: "Choose one answer.",
  multi: "Choose all that are right.",
  order: "Click the steps in the order in which they happen.",
};

/** A question that code can check: one answer, several answers, or an order. */
export function Quiz({ answer, project, refresh }: { answer: Answer; project: string; refresh: () => Promise<unknown> }) {
  const [chosen, setChosen] = useState<number[]>(answer.given?.choice ?? []);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const { type = "single", options = [] } = answer;
  const done = answer.state === "done";
  const complete = type === "order" ? chosen.length === options.length : chosen.length > 0;

  function toggle(option: number) {
    if (done || busy) return;
    if (type === "single") setChosen([option]);
    else setChosen(chosen.includes(option) ? chosen.filter((one) => one !== option) : [...chosen, option]);
  }
  async function submit() {
    if (!complete || done || busy) return;
    setBusy(true);
    setError("");
    try {
      await api("POST", `/answers/${answer.id}`, { choice: chosen });
      await refresh();
    } catch (problem) {
      setError(message(problem));
    } finally {
      setBusy(false);
    }
  }
  const onKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.ctrlKey || event.metaKey || event.altKey || (event.target as HTMLElement).closest("input, textarea, a, dialog")) return;
    const option = event.key.length === 1 ? LETTERS.indexOf(event.key.toUpperCase()) : -1;
    if (option >= 0 && option < options.length) toggle(option);
    else if (event.key === "Enter" && !(event.target as HTMLElement).closest("button")) submit();
  });
  useEffect(() => {
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div>
      <h1 className="text-2xl leading-snug font-semibold tracking-normal">
        <Rich text={answer.prompt} />
      </h1>
      {answer.code && (
        // biome-ignore lint/a11y/noNoninteractiveTabindex: long code must be scrollable with the keyboard
        <pre tabIndex={0} className="mt-5 overflow-x-auto rounded-box border border-line bg-card p-4 text-[0.8125rem] leading-6">
          {answer.code}
        </pre>
      )}
      <p className="mt-5 mb-2 text-soft">{HOW[type]}</p>
      <ul className="grid gap-2.5">
        {options.map((option, index) => {
          const picked = chosen.includes(index);
          const right =
            done && (type === "order" ? answer.answer?.indexOf(index) === chosen.indexOf(index) : !!answer.answer?.includes(index));
          const wrong = done && !right && (picked || type === "order");
          const sign =
            type === "order" ? (done ? (answer.answer ?? []).indexOf(index) + 1 : picked ? chosen.indexOf(index) + 1 : "") : LETTERS[index];
          return (
            <li key={index}>
              <button
                type="button"
                aria-pressed={picked}
                disabled={done}
                onClick={() => toggle(index)}
                className={`flex min-h-13 w-full items-center gap-3.5 rounded-lg border px-4 py-2.5 text-left transition-colors disabled:cursor-default ${
                  done
                    ? right
                      ? "border-good/50 bg-good-soft"
                      : wrong
                        ? "border-bad/50 bg-bad-soft"
                        : "border-line bg-card text-soft"
                    : picked
                      ? "border-ink bg-marked"
                      : "border-line bg-card hover:border-soft"
                }`}
              >
                <kbd
                  className={`grid size-7 shrink-0 place-items-center rounded border font-mono text-sm ${picked && !done ? "border-ink" : "border-line text-soft"}`}
                >
                  {sign}
                </kbd>
                <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">
                  <Rich text={option} />
                </span>
                {done && right && (
                  <Check className="size-5 shrink-0 text-good" aria-label={type === "order" ? "Right place" : "Right answer"} />
                )}
                {wrong && <X className="size-5 shrink-0 text-bad" aria-label={type === "order" ? "Another place" : "Wrong"} />}
              </button>
            </li>
          );
        })}
      </ul>
      {error && (
        <Notice tone="bad" className="mt-4">
          {error}
        </Notice>
      )}
      {!done ? (
        <div className="mt-6 flex gap-3">
          <Button look="main" disabled={!complete} busy={busy} onClick={submit}>
            Check my answer
          </Button>
          {type === "order" && chosen.length > 0 && (
            <Button look="quiet" onClick={() => setChosen([])}>
              Start again
            </Button>
          )}
        </div>
      ) : (
        <section aria-live="polite" className="mt-7">
          <h2 className={`text-xl ${answer.right ? "text-good" : answer.right === false ? "text-bad" : "text-soft"}`}>
            {answer.right ? "Right" : answer.right === false ? "Not right" : "Not counted"}
          </h2>
          <p className="mt-1.5 mb-4">
            <Rich text={answer.text ?? ""} />
          </p>
          <Evidence places={answer.evidence ?? []} project={project} />
          <Disagree answer={answer.id} fact={-1} disputed={!!answer.disputed} refresh={refresh} />
        </section>
      )}
    </div>
  );
}
