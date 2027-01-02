"use client";

import { X } from "lucide-react";
import Link from "next/link";
import { type FormEvent, type ReactNode, useId, useState } from "react";
import { LessonLink, Way } from "@/components/learn";
import { Button, codeLink, inputLook } from "@/components/ui";
import { api, message } from "@/lib/api";
import { marks, short } from "@/lib/text";
import type { Basis, Block, Place, Sentence } from "@/lib/types";

/** A text of the course, with **bold**, *italic* and `code`. */
export function Prose({ text }: { text: string }) {
  return <Pieces pieces={marks(text)} />;
}

function Pieces({ pieces }: { pieces: ReturnType<typeof marks> }): ReactNode {
  return pieces.map((piece, index) => {
    if (piece.kind === "plain") return piece.text;
    if (piece.kind === "italic") return <em key={index}>{piece.text}</em>;
    if (piece.kind === "bold")
      return (
        <strong key={index} className="font-semibold">
          <Pieces pieces={piece.inside} />
        </strong>
      );
    return (
      <code key={index} className="rounded bg-sunk px-1 py-px text-[0.88em] [overflow-wrap:anywhere]">
        {piece.text}
      </code>
    );
  });
}

/** How sure a statement is. General knowledge has no label, because most of a lesson is that. */
const TAGS: Partial<Record<Basis, { text: string; look: string }>> = {
  code: { text: "From your code", look: "marked text-ink" },
  words: { text: "Your own words", look: "text-good" },
  better: { text: "Could be better", look: "text-warn" },
  you: { text: "Only you know this", look: "text-link" },
};
export function Tag({ basis }: { basis: Basis }) {
  const tag = TAGS[basis];
  return tag ? <span className={`shrink-0 text-sm ${tag.look}`}>{tag.text}</span> : null;
}

/** The places that prove a sentence, as small links behind it. */
export function Proof({ places, project, most = 3 }: { places: Place[]; project: string; most?: number }) {
  return places.slice(0, most).map((place) => (
    <Link
      key={`${place.path}:${place.line}`}
      href={codeLink(project, place.path, place.line)}
      title={place.path}
      className="ml-2 font-mono text-[0.8125rem] [overflow-wrap:anywhere] text-link underline-offset-3 hover:underline"
    >
      {short(place.path)}:{place.line}
    </Link>
  ));
}

function Paragraphs({ texts }: { texts: string[] }) {
  return texts.map((text, index) => (
    <p key={index}>
      <Prose text={text} />
    </p>
  ));
}

/** Something that no code can tell. What is written here appears in the interview answers too. */
export function Gap({
  topic,
  text,
  saved = "",
  project,
  refresh,
}: {
  topic: string;
  text: string;
  saved?: string;
  project: string;
  refresh: () => Promise<unknown>;
}) {
  const id = useId();
  const [state, setState] = useState<"" | "saving" | "saved">("");
  const [problem, setProblem] = useState("");
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const reason = new FormData(event.currentTarget).get("reason");
    setState("saving");
    setProblem("");
    try {
      await api("PUT", `/projects/${project}/decisions`, { topic, reason });
      setState("saved");
      await refresh();
    } catch (fault) {
      setProblem(message(fault));
      setState("");
    }
  }
  return (
    <form onSubmit={save} className="grid grid-cols-1 gap-2.5 rounded-box border border-dashed border-soft/60 p-4">
      <label htmlFor={id}>
        <Prose text={text} />
      </label>
      <textarea
        id={id}
        name="reason"
        rows={2}
        maxLength={2000}
        defaultValue={saved}
        onChange={() => setState("")}
        placeholder="In your own words"
        className={`${inputLook} resize-y`}
      />
      {problem && (
        <p role="alert" className="text-sm text-bad">
          {problem}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" busy={state === "saving"}>
          Save
        </Button>
        <span role="status" className="text-sm text-soft">
          {state === "saved" ? "Saved. Your interview answers use it now." : "Your interview answers will use it."}
        </span>
      </div>
    </form>
  );
}

/** What can be said in an interview. Every sentence says where it comes from, and what is missing can be filled in here. */
export function Spoken({ answer, project, refresh }: { answer: Sentence[]; project: string; refresh: () => Promise<unknown> }) {
  return (
    <div className="grid grid-cols-1 gap-3.5 border-l-3 border-marker pl-5 text-lg leading-relaxed">
      {answer.map((part, index) =>
        part.basis === "you" && part.topic ? (
          <div key={part.topic} className="text-base">
            <Gap topic={part.topic} text={part.text} project={project} refresh={refresh} />
          </div>
        ) : (
          <p key={index}>
            <Prose text={part.text} />
            <Proof places={part.evidence ?? []} project={project} most={2} />
          </p>
        ),
      )}
    </div>
  );
}

export function Numbered({ steps }: { steps: string[] }) {
  return (
    <ol className="grid grid-cols-1 gap-3">
      {steps.map((step, index) => (
        <li key={index} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3">
          <span aria-hidden="true" className="grid size-7 place-items-center rounded-full bg-sunk text-sm font-medium">
            {index + 1}
          </span>
          <p>
            <Prose text={step} />
          </p>
        </li>
      ))}
    </ol>
  );
}

function CodeBlock({ block, project }: { block: Extract<Block, { kind: "code" }>; project: string }) {
  return (
    <figure>
      <pre
        // biome-ignore lint/a11y/noNoninteractiveTabindex: long lines must be scrollable with the keyboard
        tabIndex={0}
        className="overflow-x-auto rounded-box border border-line bg-card p-4 text-[0.8125rem] leading-6"
      >
        <code>{block.code}</code>
      </pre>
      <figcaption className="mt-1.5 text-sm text-soft">
        {block.path ? (
          <>
            <Link href={codeLink(project, block.path, block.line)} className="font-mono text-link underline-offset-3 hover:underline">
              {short(block.path)}:{block.line}
            </Link>
            {!!block.more && ` and ${block.more} more lines`}
          </>
        ) : (
          "A small example, not from your project"
        )}
      </figcaption>
    </figure>
  );
}

/** Code of the project, with a sentence under each line. */
function CodeLines({ block, project }: { block: Extract<Block, { kind: "lines" }>; project: string }) {
  return (
    <div>
      <ol className="divide-y divide-line overflow-hidden rounded-box border border-line bg-card">
        {block.lines.map((line) => (
          <li key={line.line} className="grid grid-cols-[2.75rem_minmax(0,1fr)] gap-x-2 px-3 py-2.5">
            <span className="pt-0.5 text-right font-mono text-[0.8125rem] text-soft">{line.line}</span>
            <div className="min-w-0">
              <code className="text-[0.8125rem] [overflow-wrap:anywhere]">{line.code}</code>
              <p className="text-soft">
                <Prose text={line.text} />
              </p>
            </div>
          </li>
        ))}
      </ol>
      <p className="mt-1.5 text-sm text-soft">
        <Link href={codeLink(project, block.path, block.lines[0]?.line)} className="font-mono text-link underline-offset-3 hover:underline">
          {short(block.path)}
        </Link>
        {block.more > 0 && `, and ${block.more} more lines there`}
      </p>
    </div>
  );
}

function Table({ block }: { block: Extract<Block, { kind: "table" }> }) {
  return (
    // biome-ignore lint/a11y/noNoninteractiveTabindex: a wide table must be scrollable with the keyboard
    <section aria-label={block.title || "Table"} tabIndex={0} className="overflow-x-auto rounded-box border border-line bg-card">
      <table className="w-full min-w-lg text-left text-[0.9375rem]">
        <thead>
          <tr className="text-sm text-soft">
            {block.head.map((name) => (
              <th key={name} className="px-3.5 py-2 font-medium">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {block.rows.map((row, index) => (
            <tr key={index} className="border-t border-line align-top">
              {row.map((cell, place) => (
                <td key={place} className="px-3.5 py-2">
                  <Prose text={cell} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function Items({ items, tone }: { items: string[]; tone?: "mistakes" | "remember" }) {
  if (tone === "mistakes")
    return (
      <ul className="grid grid-cols-1 gap-2">
        {items.map((item) => (
          <li key={item} className="grid grid-cols-[1.25rem_minmax(0,1fr)] gap-x-2.5">
            <X className="mt-1.5 size-4 text-bad" aria-hidden />
            <span>
              <Prose text={item} />
            </span>
          </li>
        ))}
      </ul>
    );
  return (
    <ul className="grid list-disc grid-cols-1 gap-1.5 pl-5">
      {items.map((item) => (
        <li key={item}>
          <Prose text={item} />
        </li>
      ))}
    </ul>
  );
}

function Content({ block, project, refresh }: { block: Block; project: string; refresh: () => Promise<unknown> }): ReactNode {
  switch (block.kind) {
    case "text":
    case "note":
    case "example":
      return <Paragraphs texts={block.text} />;
    case "say":
      return (
        <div className="grid grid-cols-1 gap-2 border-l-3 border-marker pl-5 text-lg leading-relaxed">
          <Paragraphs texts={block.text} />
        </div>
      );
    case "quotes":
      return block.quotes.map((quote, index) => (
        <blockquote key={index} className="border-l-2 border-line pl-4">
          <span className="whitespace-pre-wrap [overflow-wrap:anywhere]">{quote.text}</span>
          <Proof places={[quote]} project={project} />
        </blockquote>
      ));
    case "facts":
      return (
        <>
          <ul className="grid grid-cols-1 gap-2.5">
            {block.facts.map((fact, index) => (
              <li key={index} className="border-b border-line pb-2.5 last:border-0 last:pb-0">
                <Prose text={fact.text} />
                <Proof places={fact.evidence} project={project} />
                {fact.better && (
                  <p className="mt-1">
                    <span className="font-medium text-warn">Could be better: </span>
                    <Prose text={fact.better} />
                  </p>
                )}
                {fact.idea && (
                  <p className="mt-0.5 text-sm">
                    <LessonLink project={project} id={fact.idea} />
                  </p>
                )}
              </li>
            ))}
          </ul>
          {block.after && <Paragraphs texts={[block.after]} />}
        </>
      );
    case "ask":
      return <Gap topic={block.topic} text={block.text.join(" ")} saved={block.saved} project={project} refresh={refresh} />;
    case "steps":
      return <Numbered steps={block.steps} />;
    case "list":
      return <Items items={block.items} tone={block.tone} />;
    case "table":
      return (
        <>
          <Table block={block} />
          {!!block.more && <p className="text-sm text-soft">And {block.more} more.</p>}
          {block.after && <Paragraphs texts={[block.after]} />}
        </>
      );
    case "flow":
      return <Way stops={block.nodes} />;
    case "part":
      return (
        <>
          <p>
            <Prose text={block.text} />
            <Proof places={block.evidence} project={project} />
          </p>
          <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
            {(
              [
                ["If it stops working", block.fails],
                ["If many people come", block.grows],
              ] as const
            ).map(
              ([name, text]) =>
                text && (
                  <div key={name}>
                    <dt className="font-medium">{name}</dt>
                    <dd className="text-soft">
                      <Prose text={text} />
                    </dd>
                  </div>
                ),
            )}
          </dl>
        </>
      );
    case "links":
      return (
        <ul>
          {block.links.map((link) => (
            <li key={link.id} className="border-b border-line py-2 first:pt-0 last:border-0">
              <Link href={`/projects/${project}/learn/${link.id}`} className="font-medium text-link underline-offset-3 hover:underline">
                {link.title}
              </Link>
              <span className="block text-soft">
                <Prose text={link.text} />
              </span>
            </li>
          ))}
        </ul>
      );
    case "lines":
      return (
        <>
          <CodeLines block={block} project={project} />
          {block.after && <Paragraphs texts={[block.after]} />}
        </>
      );
    case "code":
      return (
        <>
          <CodeBlock block={block} project={project} />
          {block.after && <Paragraphs texts={[block.after]} />}
        </>
      );
    case "words":
      return (
        <dl>
          {block.words.map(([word, meaning]) => (
            <div key={word} className="grid gap-x-6 border-b border-line py-2 last:border-0 sm:grid-cols-[10rem_minmax(0,1fr)]">
              <dt className="font-medium">{word}</dt>
              <dd>
                <Prose text={meaning} />
              </dd>
            </div>
          ))}
        </dl>
      );
  }
}

/** An example, a note and what to keep in mind look different from the explanation around them. */
function frame(block: Block): string {
  if (block.kind === "example") return "rounded-box bg-sunk p-5 sm:px-6";
  if (block.kind === "note") return "rounded-box border border-warn/30 bg-warn-soft p-5 sm:px-6";
  if (block.kind === "list" && block.tone === "remember")
    return "rounded-box border border-line bg-card p-5 shadow-[inset_4px_0_var(--marker)] sm:px-6";
  return "";
}

export function Blocks({ blocks, project, refresh }: { blocks: Block[]; project: string; refresh: () => Promise<unknown> }) {
  return (
    <div className="grid grid-cols-1 gap-9 text-[1.0625rem] leading-[1.7]">
      {blocks.map((block, index) => (
        <section key={index} className={frame(block)}>
          {block.title && (
            <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <h2 className="text-[1.375rem]">
                <Prose text={block.title} />
              </h2>
              <Tag basis={block.basis} />
            </div>
          )}
          <div className="grid grid-cols-1 gap-3.5">
            <Content block={block} project={project} refresh={refresh} />
          </div>
        </section>
      ))}
    </div>
  );
}
