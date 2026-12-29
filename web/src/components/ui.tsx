"use client";

import { ArrowUpRight, LoaderCircle, X } from "lucide-react";
import Link from "next/link";
import { type ComponentProps, Fragment, type ReactNode, useEffect, useId, useRef } from "react";
import { pieces } from "@/lib/text";
import type { Covered, Place } from "@/lib/types";

const looks = {
  main: "bg-act text-on-act border-act hover:opacity-90",
  plain: "bg-card text-ink border-line hover:border-soft",
  quiet: "border-transparent text-soft hover:text-ink hover:bg-sunk",
  danger: "bg-card text-bad border-line hover:border-bad",
};
type Look = keyof typeof looks;
const shape =
  "inline-flex items-center justify-center gap-2 rounded-lg border px-4 min-h-10 py-1.5 text-[0.9375rem] font-medium transition-[opacity,border-color,background-color,color] disabled:opacity-50 disabled:cursor-not-allowed";

export function Button({
  look = "plain",
  busy,
  className = "",
  children,
  disabled,
  ...rest
}: ComponentProps<"button"> & { look?: Look; busy?: boolean }) {
  return (
    <button type="button" className={`${shape} ${looks[look]} ${className}`} disabled={disabled || busy} aria-busy={busy} {...rest}>
      {busy && <LoaderCircle className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}

export function LinkButton({ look = "plain", className = "", ...rest }: ComponentProps<typeof Link> & { look?: Look }) {
  return <Link className={`${shape} ${looks[look]} ${className}`} {...rest} />;
}

export function Card({ className = "", ...rest }: ComponentProps<"section">) {
  return <section className={`rounded-box border border-line bg-card p-5 sm:p-6 ${className}`} {...rest} />;
}

export function Field({
  label,
  hint,
  error,
  children,
}: {
  label: string;
  hint?: ReactNode;
  error?: string;
  children: (id: string, described: string) => ReactNode;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block font-medium">
        {label}
      </label>
      {children(id, `${id}-hint`)}
      <p id={`${id}-hint`} className={`mt-1.5 text-sm ${error ? "text-bad" : "text-soft"}`}>
        {error || hint}
      </p>
    </div>
  );
}

export const inputLook =
  "w-full rounded-lg border border-line bg-card px-3 min-h-11 py-2 placeholder:text-soft/80 focus:border-link focus:outline-2 focus:outline-link focus:-outline-offset-1";

/** Text of the analyzer, with `code` between backticks. */
export function Rich({ text }: { text: string }) {
  return pieces(text).map((piece, index) =>
    piece.code ? (
      <code key={index} className="rounded bg-sunk px-1 py-px text-[0.88em] [overflow-wrap:anywhere]">
        {piece.text}
      </code>
    ) : (
      piece.text
    ),
  );
}

/** The lines that prove a statement. */
export function Evidence({ places, project, most = 6 }: { places: Place[]; project?: string; most?: number }) {
  if (!places.length) return null;
  return (
    <ul className="grid gap-px overflow-hidden rounded-lg border border-line bg-line text-[0.8125rem]">
      {places.slice(0, most).map((place) => {
        const name = `${place.path.split("/").pop()}:${place.line}`;
        return (
          <li key={`${place.path}:${place.line}`} className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5 bg-card px-3 py-2">
            {project ? (
              <Link
                href={codeLink(project, place.path, place.line)}
                title={place.path}
                className="shrink-0 font-mono text-link underline-offset-3 hover:underline"
              >
                {name}
              </Link>
            ) : (
              <span className="shrink-0 font-mono text-soft">{name}</span>
            )}
            <code className="marked min-w-0 [overflow-wrap:anywhere]">{place.text.trim() || " "}</code>
          </li>
        );
      })}
    </ul>
  );
}

export const codeLink = (project: string, path: string, line?: number) =>
  `/projects/${project}/code?path=${encodeURIComponent(path)}${line ? `&line=${line}` : ""}`;

const tones = {
  plain: "border-line bg-card",
  good: "border-good/30 bg-good-soft",
  bad: "border-bad/30 bg-bad-soft",
  warn: "border-warn/30 bg-warn-soft",
};

export function Notice({
  tone = "plain",
  children,
  className = "",
}: {
  tone?: keyof typeof tones;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div role={tone === "bad" ? "alert" : "status"} className={`rounded-box border px-4 py-3 ${tones[tone]} ${className}`}>
      {children}
    </div>
  );
}

export function Loading({ text = "Loading" }: { text?: string }) {
  return (
    <p role="status" className="flex items-center gap-2.5 py-10 text-soft">
      <LoaderCircle className="size-5 animate-spin" aria-hidden /> {text}…
    </p>
  );
}

/** What a page shows until its data is there. */
export function Waiting({ error, retry }: { error?: Error; retry?: () => void }) {
  if (!error) return <Loading />;
  return (
    <Notice tone="bad" className="flex flex-wrap items-center justify-between gap-3">
      {error.message}
      {retry && <Button onClick={retry}>Try again</Button>}
    </Notice>
  );
}

export function PageTitle({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        <h1 className="text-3xl">{title}</h1>
        {children && <div className="mt-2 text-soft">{children}</div>}
      </div>
      {action}
    </header>
  );
}

export function Outside({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer noopener"
      className="inline-flex items-center gap-1 text-link underline underline-offset-3"
    >
      {children}
      <ArrowUpRight className="size-3.5" aria-hidden />
      <span className="sr-only">(opens in a new tab)</span>
    </a>
  );
}

/** Defended, weak and new questions as one bar. The numbers stand next to it, so the colours are never the only sign. */
export function CoverageBar({ covered, className = "" }: { covered: Covered; className?: string }) {
  const share = (number: number) => `${covered.total ? (number / covered.total) * 100 : 0}%`;
  return (
    <div
      role="img"
      aria-label={`${covered.defended} of ${covered.total} defended, ${covered.weak} weak`}
      className={`flex h-2 gap-0.5 overflow-hidden rounded-full bg-sunk ${className}`}
    >
      <span className="bg-good" style={{ width: share(covered.defended) }} />
      <span className="bg-bad" style={{ width: share(covered.weak) }} />
    </div>
  );
}

export function Dialog({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  const box = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    if (open && !box.current?.open) box.current?.showModal();
    if (!open) box.current?.close();
  }, [open]);
  return (
    <dialog
      ref={box}
      onClose={onClose}
      aria-labelledby={id}
      className="m-auto w-[min(34rem,calc(100vw-2rem))] rounded-box border border-line bg-card p-0 text-ink backdrop:bg-black/50"
    >
      {open && (
        <div className="p-6">
          <div className="mb-3 flex items-start justify-between gap-4">
            <h2 id={id} className="text-xl">
              {title}
            </h2>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close"
              className="-m-2 grid size-10 place-items-center rounded-lg text-soft hover:bg-sunk hover:text-ink"
            >
              <X className="size-5" aria-hidden />
            </button>
          </div>
          {children}
        </div>
      )}
    </dialog>
  );
}

/** An address that breaks after a slash, not in the middle of a word. */
export function Address({ text }: { text: string }) {
  return text.split("/").map((part, index) => (
    <Fragment key={index}>
      {index > 0 && (
        <>
          /<wbr />
        </>
      )}
      {part}
    </Fragment>
  ));
}
