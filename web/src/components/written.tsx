"use client";

import { LoaderCircle } from "lucide-react";
import { type FormEvent, type KeyboardEvent, type ReactNode, useState } from "react";
import { Feedback, MarkYourself } from "@/components/feedback";
import { Button, inputLook, Notice, Rich } from "@/components/ui";
import { api, message } from "@/lib/api";
import { LONGEST_ANSWER } from "@/lib/text";
import type { Answer } from "@/lib/types";

/** What was said, like in a conversation: the interviewer on the left, the user marked by a line. */
function Said({ by, children }: { by: "them" | "me"; children: ReactNode }) {
  return (
    <div className={by === "me" ? "ml-4 border-l-2 border-marker pl-4 sm:ml-8" : ""}>
      <p className="text-sm text-soft">{by === "me" ? "You" : "Interviewer"}</p>
      <div className="whitespace-pre-wrap [overflow-wrap:anywhere]">{children}</div>
    </div>
  );
}

function Reply({
  send,
  label,
  placeholder,
  rows,
  children,
}: {
  send: (text: string) => Promise<void>;
  label: string;
  placeholder: string;
  rows: number;
  children?: ReactNode;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [text, setText] = useState("");
  async function submit(event?: FormEvent) {
    event?.preventDefault();
    if (!text.trim() || busy) return;
    setBusy(true);
    setError("");
    try {
      await send(text.trim());
    } catch (problem) {
      setError(message(problem));
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit}>
      <label className="sr-only" htmlFor="reply">
        {label}
      </label>
      <textarea
        id="reply"
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={(event: KeyboardEvent) => {
          if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) submit();
        }}
        rows={rows}
        maxLength={LONGEST_ANSWER}
        placeholder={placeholder}
        className={`${inputLook} resize-y leading-relaxed`}
      />
      {text.length > LONGEST_ANSWER * 0.8 && (
        <p role="status" className={`mt-1.5 text-sm ${text.length < LONGEST_ANSWER ? "text-soft" : "text-bad"}`}>
          {text.length < LONGEST_ANSWER
            ? `${(LONGEST_ANSWER - text.length).toLocaleString("en")} characters left`
            : "This is as long as an answer can be. A longer text was cut off here."}
        </p>
      )}
      {error && (
        <Notice tone="bad" className="mt-3">
          {error}
        </Notice>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <Button look="main" type="submit" busy={busy} disabled={!text.trim()}>
          {label}
        </Button>
        {children}
        <span className="ml-auto hidden text-sm text-soft sm:block">Ctrl + Enter sends</span>
      </div>
    </form>
  );
}

/** A question that is answered in words, with follow-up questions, marks and facts. */
export function Written({
  answer,
  project,
  ai,
  quiet,
  refresh,
}: {
  answer: Answer;
  project: string;
  ai: boolean;
  quiet?: boolean;
  refresh: () => Promise<unknown>;
}) {
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(false);
  const { state, follow_ups: more = [] } = answer;
  async function act(path: string, body?: unknown) {
    setError("");
    setWaiting(true); // one click at a time, whichever button it is
    try {
      await api("POST", `/answers/${answer.id}${path}`, body);
      await refresh();
    } finally {
      setWaiting(false);
    }
  }
  const attempt = (path: string, body?: unknown) => act(path, body).catch((problem) => setError(message(problem)));
  const open = state === "follow-up" ? more.at(-1) : null;
  return (
    <div className="grid gap-6">
      <div>
        {quiet && <p className="mb-1 text-sm text-soft">Interviewer</p>}
        <h1 className="text-2xl leading-snug font-semibold tracking-normal">
          <Rich text={answer.prompt} />
        </h1>
      </div>
      {answer.given?.text && <Said by="me">{answer.given.text}</Said>}
      {more
        .filter((one) => one.reply !== null)
        .map((one, index) => (
          <div key={index} className="grid gap-4">
            <Said by="them">
              <Rich text={one.text} />
            </Said>
            <Said by="me">{one.reply}</Said>
          </div>
        ))}

      {state === "asked" && (
        <Reply
          key="first"
          label="Send my answer"
          rows={8}
          placeholder={
            answer.kind === "pitch"
              ? "Speak it aloud first, then write down what you said."
              : "Say it as you would in the interview, with the names from your code."
          }
          send={(text) => act("", { text })}
        />
      )}
      {state === "grading" && (
        <p role="status" className="flex items-center gap-2.5 text-soft">
          <LoaderCircle className="size-5 animate-spin" aria-hidden /> Comparing your answer with the code…
        </p>
      )}
      {open && (
        <>
          <Said by="them">
            <span className="text-lg font-medium">
              <Rich text={open.text} />
            </span>
          </Said>
          <Reply
            key={more.length}
            label="Reply"
            rows={4}
            placeholder="One or two sentences are enough."
            send={(text) => act("/follow-up", { text })}
          >
            <Button look="quiet" disabled={waiting} onClick={() => attempt("/follow-up", { text: "" })}>
              I don't know
            </Button>
          </Reply>
        </>
      )}
      {!quiet && state === "failed" && (
        <Notice tone="warn">
          <p className="font-medium">The AI couldn't mark this answer. Your text is safe.</p>
          <p className="mt-1">{answer.error}</p>
          <div className="mt-3 flex flex-wrap gap-3">
            <Button disabled={waiting} onClick={() => attempt("", { text: answer.given?.text })}>
              Try again
            </Button>
            <Button disabled={waiting} onClick={() => attempt("/self")}>
              Compare it myself
            </Button>
          </div>
        </Notice>
      )}
      {error && <Notice tone="bad">{error}</Notice>}
      {!quiet && (state === "self" || state === "done") && answer.error && <Notice tone="warn">{answer.error}</Notice>}
      {!quiet && state === "self" && <MarkYourself answer={answer} project={project} refresh={refresh} />}
      {!quiet && state === "done" && <Feedback answer={answer} project={project} ai={ai} refresh={refresh} />}
    </div>
  );
}
