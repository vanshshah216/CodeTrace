"use client";

import { LoaderCircle, MessageCircleQuestion, Trash2 } from "lucide-react";
import { type FormEvent, type KeyboardEvent, useEffect, useId, useRef, useState } from "react";
import { Prose } from "@/components/blocks";
import { Button, Dialog, inputLook, Notice } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import type { LessonPage, Talk } from "@/lib/types";

function Paragraph({ part }: { part: Talk["reply"][number] }) {
  if (part.basis === "check")
    return (
      <p className="border-l-2 border-marker pl-3">
        <span className="font-medium">And you: </span>
        <Prose text={part.text} />
      </p>
    );
  return (
    <div className={part.basis === "note" ? "text-sm text-soft" : ""}>
      <p>
        <Prose text={part.text} />
      </p>
      {part.basis === "unsure" && (
        <p className="mt-1 text-sm text-warn">
          {part.names?.length ? `Your project has no ${part.names.map((name) => `“${name}”`).join(" or ")}.` : "This couldn't be checked."}{" "}
          Don't rely on this sentence.
        </p>
      )}
    </div>
  );
}

function Reply({ talk }: { talk: Talk }) {
  const ai = talk.state === "done" && talk.served_by !== "lesson";
  return (
    <li className="grid grid-cols-1 gap-3">
      <p className="ml-auto max-w-[90%] rounded-box bg-sunk px-3.5 py-2 [overflow-wrap:anywhere] whitespace-pre-wrap">{talk.question}</p>
      {talk.state === "waiting" && (
        <p role="status" className="flex items-center gap-2 text-soft">
          <LoaderCircle className="size-4 animate-spin" aria-hidden /> Thinking about your question…
        </p>
      )}
      {talk.state === "failed" && <Notice tone="warn">{talk.error || "No answer came. Please ask again."}</Notice>}
      {talk.reply.length > 0 && (
        <div className="grid grid-cols-1 gap-2.5 leading-relaxed">
          {talk.reply.map((part, index) => (
            <Paragraph key={index} part={part} />
          ))}
          {ai && <p className="text-sm text-soft">Written by an AI that knows this lesson and your code. It can still be wrong.</p>}
        </div>
      )}
    </li>
  );
}

const choice =
  "min-h-10 rounded-lg border border-line bg-card px-3 py-1.5 text-left text-[0.9375rem] hover:border-soft disabled:cursor-not-allowed disabled:opacity-50";

function Panel({ lesson, project }: { lesson: LessonPage; project: string }) {
  const address = `/projects/${project}/talks?lesson=${encodeURIComponent(lesson.id)}`;
  const { data: talks, mutate } = useApi<Talk[]>(address, {
    refreshInterval: (found) => (found?.some((talk) => talk.state === "waiting") ? 1200 : 0),
    revalidateOnFocus: false,
  });
  const [text, setText] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [all, setAll] = useState(false);
  const box = useRef<HTMLElement>(null);
  const field = useRef<HTMLTextAreaElement>(null);
  const id = useId(); // the panel exists twice on a small screen
  const waiting = !!talks?.some((talk) => talk.state === "waiting");
  const last = `${talks?.length}${talks?.at(-1)?.state}`;

  // Show the newest question at the top of the panel, so that its answer is read from the beginning.
  // biome-ignore lint/correctness/useExhaustiveDependencies: it scrolls when something new has arrived
  useEffect(() => {
    const list = box.current;
    const newest = list?.querySelector<HTMLElement>("li:last-child");
    if (list && newest) list.scrollTop = newest.offsetTop - list.offsetTop - 12;
  }, [last]);

  async function ask(body: { form?: string; question?: string }, name: string) {
    setBusy(name);
    setError("");
    try {
      const talk = await api<Talk>("POST", `/projects/${project}/talks`, { lesson: lesson.id, ...body });
      await mutate((old = []) => [...old, talk], { revalidate: talk.state === "waiting" });
      if (body.question) setText("");
    } catch (problem) {
      setError(message(problem));
    } finally {
      setBusy("");
    }
  }
  async function clear() {
    await api("DELETE", address).catch((problem) => setError(message(problem)));
    await mutate();
  }
  function submit(event?: FormEvent) {
    event?.preventDefault();
    if (text.trim() && !busy && !waiting) ask({ question: text.trim() }, "text");
  }

  const used = new Set(talks?.map((talk) => talk.form));
  const buttons = lesson.buttons
    .filter((button) => button.ready || lesson.ai)
    .sort((a, b) => Number(used.has(a.id)) - Number(used.has(b.id)));
  const shown = all || !talks?.length ? buttons : buttons.slice(0, 3);
  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      {!!talks?.length && (
        // biome-ignore lint/a11y/noNoninteractiveTabindex: a long talk must be scrollable with the keyboard
        <section ref={box} aria-label="Your questions and the answers" tabIndex={0} className="min-h-24 flex-1 overflow-y-auto pr-1">
          <ul className="grid grid-cols-1 gap-6 pb-2" aria-live="polite">
            {talks.map((talk) => (
              <Reply key={talk.id} talk={talk} />
            ))}
          </ul>
        </section>
      )}
      <div className="grid grid-cols-1 gap-1.5">
        {shown.map((button) => (
          <button
            key={button.id}
            type="button"
            disabled={!!busy || waiting}
            onClick={() => ask({ form: button.id }, button.id)}
            className={choice}
          >
            {button.text}
          </button>
        ))}
        {(all || !talks?.length) && (
          <button
            type="button"
            className={choice}
            onClick={() => {
              setText(`What is the difference between ${lesson.title.split(":")[0]} and `);
              field.current?.focus();
            }}
          >
            What is the difference between these two concepts?
          </button>
        )}
        {!!talks?.length && (
          <span className="flex flex-wrap justify-between gap-x-4 text-sm">
            <button type="button" onClick={() => setAll(!all)} className="min-h-8 text-link underline-offset-3 hover:underline">
              {all ? "Fewer questions" : "More questions"}
            </button>
            <button type="button" onClick={clear} className="inline-flex min-h-8 items-center gap-1.5 text-soft hover:text-ink">
              <Trash2 className="size-3.5" aria-hidden /> Clear this talk
            </button>
          </span>
        )}
      </div>
      <form onSubmit={submit} className="grid grid-cols-1 gap-2">
        <label htmlFor={id} className="sr-only">
          Your own question
        </label>
        <textarea
          ref={field}
          id={id}
          rows={2}
          maxLength={1000}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event: KeyboardEvent) => {
            if (event.key !== "Enter" || event.shiftKey) return;
            event.preventDefault();
            submit();
          }}
          placeholder="Or ask in your own words"
          className={`${inputLook} resize-none`}
        />
        {error && <Notice tone="bad">{error}</Notice>}
        <Button type="submit" look="main" busy={busy === "text"} disabled={!text.trim() || waiting}>
          Ask
        </Button>
        {!lesson.ai && (
          <p className="text-sm text-soft">
            The AI is off for this project, so your own questions are answered from the texts of the course. You can allow it on the
            overview.
          </p>
        )}
      </form>
    </div>
  );
}

/** The teacher of this lesson: beside the text on a wide screen, behind a button on a small one. */
export function Tutor({ lesson, project }: { lesson: LessonPage; project: string }) {
  const [open, setOpen] = useState(false);
  const title = "Ask about this lesson";
  return (
    <>
      <aside
        aria-label={title}
        className="sticky top-20 hidden max-h-[calc(100dvh-6.5rem)] flex-col self-start rounded-box border border-line bg-page p-4 xl:flex"
      >
        <h2 className="mb-3 text-lg">{title}</h2>
        <Panel lesson={lesson} project={project} />
      </aside>
      <Button look="main" onClick={() => setOpen(true)} className="fixed right-4 bottom-4 z-10 shadow-lg xl:hidden">
        <MessageCircleQuestion className="size-5" aria-hidden /> {title}
      </Button>
      <Dialog open={open} onClose={() => setOpen(false)} title={title}>
        <Panel lesson={lesson} project={project} />
      </Dialog>
    </>
  );
}
