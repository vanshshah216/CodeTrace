"use client";

import { Check, CircleHelp, Flag, Minus, X } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button, Evidence, Loading, Notice, Rich } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import type { Answer, Explanation, Mark, Verdict } from "@/lib/types";

const VERDICTS: Record<Verdict, { icon: typeof Check; look: string; text: string; choice: string }> = {
  stated: { icon: Check, look: "text-good", text: "You said this", choice: "I said it" },
  contradicted: { icon: X, look: "text-bad", text: "You said something else", choice: "I said the opposite" },
  missing: { icon: Minus, look: "text-warn", text: "You didn't mention it", choice: "I left it out" },
  "can't tell": { icon: CircleHelp, look: "text-soft", text: "Not clear from your words", choice: "Unclear" },
};

/** Every mark can be wrong. What the user objects to doesn't count, and is kept so that it can be repaired. */
export function Disagree({
  answer,
  fact,
  disputed,
  refresh,
}: {
  answer: string;
  fact: number;
  disputed: boolean;
  refresh: () => Promise<unknown>;
}) {
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
  if (disputed) return <p className="mt-2 text-sm text-soft">You disagreed. This no longer counts.</p>;
  async function send(wrong: "fact" | "verdict") {
    try {
      await api("POST", `/answers/${answer}/disputes`, { fact, wrong });
      await refresh();
    } catch (problem) {
      setError(message(problem));
    }
  }
  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="mt-1.5 inline-flex min-h-8 items-center gap-1.5 text-sm text-soft hover:text-ink"
      >
        <Flag className="size-3.5" aria-hidden /> I disagree
      </button>
    );
  }
  return (
    <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
      <span>What is wrong?</span>
      <Button className="min-h-8 px-3 text-sm" onClick={() => send("fact")}>
        {fact < 0 ? "The solution" : "This statement about my code"}
      </Button>
      {fact >= 0 && (
        <Button className="min-h-8 px-3 text-sm" onClick={() => send("verdict")}>
          The mark
        </Button>
      )}
      <Button look="quiet" className="min-h-8 px-3 text-sm" onClick={() => setOpen(false)}>
        Cancel
      </Button>
      {error && <span className="text-bad">{error}</span>}
    </div>
  );
}

function FactRow({
  answer,
  index,
  mark,
  project,
  refresh,
}: {
  answer: Answer;
  index: number;
  mark: Mark;
  project: string;
  refresh: () => Promise<unknown>;
}) {
  const fact = answer.facts?.[index];
  const { icon: Icon, look, text } = VERDICTS[mark.verdict];
  if (!fact) return null;
  return (
    <li
      className={`grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-3 border-t border-line py-4 first:border-0 ${mark.disputed ? "opacity-60" : ""}`}
    >
      <Icon className={`mt-1 size-5 ${look}`} aria-hidden />
      <div>
        <p className="font-medium">
          <Rich text={fact.text} />
        </p>
        <p className={`text-sm ${look}`}>
          {text}
          {mark.hinted ? ", after a hint" : ""}
          {mark.quote && (
            <>
              : <q className="marked text-ink">{mark.quote}</q>
            </>
          )}
        </p>
        {mark.verdict === "can't tell" && mark.problem && (
          <p className="text-sm text-soft">CodeTrace isn't sure, so it doesn't call this wrong.</p>
        )}
        <div className="mt-2.5">
          <Evidence places={fact.evidence} project={project} most={3} />
        </div>
        <Disagree answer={answer.id} fact={index} disputed={mark.disputed} refresh={refresh} />
      </div>
    </li>
  );
}

export function verdictOf(answer: Answer): { text: string; tone: string } {
  if (answer.right === null) return { text: answer.state === "self" ? "Not marked yet" : "Not counted", tone: "text-soft" };
  if (answer.right) return { text: answer.score === 1 ? "Complete" : "This holds in an interview", tone: "text-good" };
  const wrong = answer.marks?.some((mark) => mark.verdict === "contradicted" && !mark.disputed);
  return { text: wrong ? "Something in it is wrong" : "Important points are missing", tone: "text-bad" };
}

/** The marks for a written answer. */
export function Feedback({
  answer,
  project,
  ai,
  refresh,
}: {
  answer: Answer;
  project: string;
  ai: boolean;
  refresh: () => Promise<unknown>;
}) {
  const verdict = verdictOf(answer);
  const marks = answer.marks ?? [];
  const said = marks.filter((mark) => mark.verdict === "stated").length;
  const opinion = !answer.facts?.some((fact) => fact.evidence.length);
  return (
    <section aria-live="polite">
      <h2 className={`text-xl ${verdict.tone}`}>{verdict.text}</h2>
      <p className="mt-1 text-soft">
        {said} of {marks.length} {opinion ? "points of a good answer" : "facts"} in your answer
        {answer.marked_by === "self" ? ", by your own marks" : ""}.
        {answer.marked_by && answer.marked_by !== "self" && (
          <>
            {" "}
            An AI compared them, so a verdict can be wrong. Check it yourself.{" "}
            <Link href="/accuracy" className="text-link underline underline-offset-3">
              How often is it wrong?
            </Link>
          </>
        )}
      </p>
      <ul className="mt-3">
        {marks.map((mark, index) => (
          <FactRow key={index} answer={answer} index={index} mark={mark} project={project} refresh={refresh} />
        ))}
      </ul>
      {answer.given?.text && <Better answer={answer} refresh={refresh} />}
      {ai && answer.explainable && <Explain question={answer.question_id} project={project} />}
    </section>
  );
}

/** The same answer as it could sound in an interview. Made only when somebody asks for it. */
function Better({ answer, refresh }: { answer: Answer; refresh: () => Promise<unknown> }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const { better } = answer;
  async function ask() {
    setBusy(true);
    setError("");
    try {
      await api("POST", `/answers/${answer.id}/better`);
      await refresh();
    } catch (problem) {
      setError(message(problem));
    } finally {
      setBusy(false);
    }
  }
  if (better?.waiting) return <Loading text="Writing it the way you could say it" />;
  if (better?.answer)
    return (
      <div className="mt-6 border-t border-line pt-5">
        <h3 className="text-lg">How you could say it</h3>
        {better.good && (
          <p className="mt-2">
            <span className="font-medium text-good">You already said: </span>
            <Rich text={better.good} />
          </p>
        )}
        <p className="mt-3 border-l-3 border-marker pl-5 text-lg leading-relaxed">
          <Rich text={better.answer} />
        </p>
        {better.tip && (
          <p className="mt-3">
            <span className="font-medium">For the next time: </span>
            <Rich text={better.tip} />
          </p>
        )}
        {better.service && (
          <p className="mt-2 text-sm text-soft">
            Written by an AI from your answer and the facts above. Check that it is true for you before you say it.
          </p>
        )}
      </div>
    );
  return (
    <div className="mt-4 border-t border-line pt-5">
      <Button busy={busy} onClick={ask}>
        How could I say it better?
      </Button>
      {(error || better?.error) && (
        <Notice tone="warn" className="mt-3">
          {error || better?.error}
        </Notice>
      )}
    </div>
  );
}

/** Without an AI, the user compares. The facts come from the code, so this is honest work, not guessing. */
export function MarkYourself({ answer, project, refresh }: { answer: Answer; project: string; refresh: () => Promise<unknown> }) {
  const facts = answer.facts ?? [];
  // Your own reasons can be left out, but nobody can prove that they are wrong.
  const choices: Verdict[] = ["choice", "pitch", "design"].includes(answer.kind)
    ? ["stated", "missing"]
    : ["stated", "missing", "contradicted"];
  const [verdicts, setVerdicts] = useState<(Verdict | null)[]>(facts.map(() => null));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function save() {
    setBusy(true);
    setError("");
    try {
      await api("POST", `/answers/${answer.id}/marks`, { verdicts });
      await refresh();
    } catch (problem) {
      setError(message(problem));
      setBusy(false);
    }
  }
  return (
    <section>
      <h2 className="text-xl">Compare your answer</h2>
      <p className="mt-1 text-soft">Which of these did you say? Be strict: an interviewer only counts what you said, not what you meant.</p>
      <ol className="mt-3">
        {facts.map((fact, index) => (
          <li key={fact.text} className="border-t border-line py-4 first:border-0">
            <fieldset>
              <legend className="font-medium">
                <Rich text={fact.text} />
              </legend>
              <div className="my-2.5">
                <Evidence places={fact.evidence} project={project} most={2} />
              </div>
              <div className="flex flex-wrap gap-2">
                {choices.map((verdict) => {
                  const on = verdicts[index] === verdict;
                  return (
                    <label
                      key={verdict}
                      className={`inline-flex min-h-10 cursor-pointer items-center rounded-lg border px-3.5 has-focus-visible:outline-2 has-focus-visible:outline-link ${on ? "border-ink bg-marked" : "border-line bg-card hover:border-soft"}`}
                    >
                      <input
                        type="radio"
                        name={`${answer.id}-${index}`}
                        className="sr-only"
                        checked={on}
                        onChange={() => setVerdicts(verdicts.map((one, place) => (place === index ? verdict : one)))}
                      />
                      {VERDICTS[verdict].choice}
                    </label>
                  );
                })}
              </div>
            </fieldset>
          </li>
        ))}
      </ol>
      {error && <Notice tone="bad">{error}</Notice>}
      <Button look="main" className="mt-3" busy={busy} disabled={verdicts.includes(null)} onClick={save}>
        Save my marks
      </Button>
    </section>
  );
}

function Explain({ question, project }: { question: string; project: string }) {
  const path = `/questions/${question}/explanation`;
  const { data, mutate } = useApi<Explanation>(path, { refreshInterval: (found) => (found?.waiting ? 1200 : 0), revalidateOnFocus: false });
  const [error, setError] = useState("");
  async function ask() {
    setError("");
    try {
      await mutate(await api<Explanation>("POST", path), { revalidate: false });
    } catch (problem) {
      setError(message(problem));
    }
  }
  if (data?.waiting) return <Loading text="Explaining the code" />;
  if (data?.sentences?.length) {
    return (
      <div className="mt-6 border-t border-line pt-5">
        <h3 className="text-lg">How this code works</h3>
        <ol className="mt-3 grid gap-4">
          {data.sentences.map((sentence) => (
            <li key={sentence.text}>
              <p className="mb-1.5">
                <Rich text={sentence.text} />
              </p>
              <Evidence places={sentence.lines} project={project} most={3} />
            </li>
          ))}
        </ol>
        <p className="mt-3 text-sm text-soft">
          Written by an AI. The names in each sentence were checked against the lines below it
          {data.dropped
            ? `, and ${data.dropped} ${data.dropped === 1 ? "sentence that failed was" : "sentences that failed were"} removed`
            : ""}
          . The meaning can still be wrong.
        </p>
      </div>
    );
  }
  return (
    <div className="mt-4 border-t border-line pt-5">
      <Button onClick={ask}>Explain this code to me</Button>
      {data?.sentences && !error && <Notice className="mt-3">The AI's explanation didn't match the code, so none of it is shown.</Notice>}
      {(error || data?.error) && (
        <Notice tone="warn" className="mt-3">
          {error || data?.error}
        </Notice>
      )}
    </div>
  );
}
