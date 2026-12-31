"use client";

import { ChevronRight, FlaskConical } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { LessonLink } from "@/components/learn";
import { AskMe } from "@/components/practise";
import { ImportAgain, useProject } from "@/components/project";
import { codeLink, inputLook, PageTitle, Rich, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { languageOf, lines } from "@/lib/highlight";
import { count, isRoute, split } from "@/lib/text";
import { type Folder, tree } from "@/lib/tree";
import type { CodeFile, CodeSymbol, FileHead, Step } from "@/lib/types";

function FolderView({ folder, project, chosen, open }: { folder: Folder; project: string; chosen: string; open: boolean }) {
  return (
    <ul className={folder.name ? "ml-2 border-l border-line pl-2" : ""}>
      {folder.folders.map((inner) => (
        <li key={inner.path}>
          <details open={open || chosen.startsWith(`${inner.path}/`)} className="group/f">
            <summary className="flex min-h-9 list-none items-center gap-1.5 rounded px-1.5 text-sm hover:bg-sunk [&::-webkit-details-marker]:hidden">
              <ChevronRight className="size-3.5 shrink-0 text-soft transition-transform [[open]>summary>&]:rotate-90" aria-hidden />
              <span className="truncate">{inner.name}</span>
            </summary>
            <FolderView folder={inner} project={project} chosen={chosen} open={open} />
          </details>
        </li>
      ))}
      {folder.files.map((file) => (
        <li key={file.path}>
          <Link
            href={codeLink(project, file.path)}
            aria-current={file.path === chosen ? "true" : undefined}
            className={`flex min-h-9 items-center gap-2 rounded px-2 font-mono text-[0.8125rem] ${file.path === chosen ? "bg-sunk font-medium" : "hover:bg-sunk"}`}
          >
            <span className="truncate">{file.path.split("/").pop()}</span>
            {file.test && <FlaskConical className="size-3.5 shrink-0 text-soft" aria-label="Test" />}
          </Link>
        </li>
      ))}
    </ul>
  );
}

function Uses({ title, items, project }: { title: string; items: CodeSymbol["uses"]; project: string }) {
  if (!items.length) return null;
  return (
    <div>
      <h4 className="font-sans text-sm font-medium tracking-normal text-soft">{title}</h4>
      <ul className="mt-1">
        {items.slice(0, 12).map((item) => (
          <li key={`${item.id}${item.line}`} className="font-mono text-[0.8125rem] [overflow-wrap:anywhere]">
            {isRoute(item.id) ? (
              <Link
                className="text-link underline underline-offset-3"
                href={`/projects/${project}/requests?route=${encodeURIComponent(item.id)}`}
              >
                {item.id.replace("route::", "")}
              </Link>
            ) : (
              <Link className="text-link underline underline-offset-3" href={codeLink(project, split(item.id).path)}>
                {split(item.id).name || split(item.id).file}
              </Link>
            )}
            <span className="text-soft"> {split(item.id).name && !isRoute(item.id) ? split(item.id).file : ""}</span>
          </li>
        ))}
        {items.length > 12 && <li className="text-sm text-soft">and {items.length - 12} more</li>}
      </ul>
    </div>
  );
}

function SymbolInfo({ symbol, project }: { symbol: CodeSymbol; project: string }) {
  const nothing = !symbol.uses.length && !symbol.used_by.length && !symbol.data.length;
  return (
    <div className="grid gap-4">
      <div>
        <h3 className="font-mono text-base font-semibold tracking-normal [overflow-wrap:anywhere]">{symbol.name}</h3>
        <p className="text-sm text-soft">
          {symbol.kind}, lines {symbol.line} to {symbol.end}
        </p>
      </div>
      {symbol.data.length > 0 && (
        <div>
          <h4 className="font-sans text-sm font-medium tracking-normal text-soft">Database</h4>
          <ul className="mt-1 text-sm">
            {symbol.data.map((use) => (
              <li key={`${use.action}${use.target}${use.line}`}>
                {{ read: "Reads", write: "Changes", delete: "Deletes from", query: "Queries" }[use.action] ?? use.action}{" "}
                <code>{use.target}</code> <span className="text-soft">in line {use.line}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <Uses title="Used by" items={symbol.used_by} project={project} />
      <Uses title="Uses" items={symbol.uses} project={project} />
      {nothing && (
        <p className="text-sm text-soft">
          Nothing in this project calls it in a way that can be proven, and it calls nothing else of the project. A framework may call it.
        </p>
      )}
    </div>
  );
}

/** Stands above its line, as far to the right as the code. A lesson is only linked where its idea appears first. */
function Sentence({ step, indent, fresh, project }: { step: Step; indent: number; fresh: string[]; project: string }) {
  return (
    <div className="max-w-[100cqw] pt-2" style={{ paddingLeft: `calc(4.25rem + ${Math.min(indent, 12)}ch)` }}>
      <p className="max-w-[44rem] pr-4 font-sans text-[0.875rem] leading-5 whitespace-normal">
        <Rich text={step.text} />
        {fresh.map((id) => (
          <span key={id} className="text-[0.8125rem]">
            {" "}
            <LessonLink project={project} id={id} />
          </span>
        ))}
      </p>
    </div>
  );
}

/** Where each idea appears first: line → ideas. */
function firsts(steps: Step[]): Map<number, string[]> {
  const seen = new Set<string>();
  return new Map(
    steps.map((step) => {
      const fresh = step.ideas.filter((idea) => !seen.has(idea));
      for (const idea of fresh) seen.add(idea);
      return [step.line, fresh];
    }),
  );
}

function CodeView({ file, line, project, words }: { file: CodeFile; line: number; project: string; words: boolean }) {
  const rows = useMemo(() => lines(file.text, languageOf(file.path)), [file]);
  const [chosen, setChosen] = useState<CodeSymbol | null>(null);
  const target = useRef<HTMLLIElement>(null);
  useEffect(() => {
    target.current?.scrollIntoView({ block: "center" }); // in braces: new browsers return a promise here
  }, []);
  const steps = useMemo(() => new Map(file.steps.map((step) => [step.line, step])), [file]);
  const fresh = useMemo(() => firsts(file.steps), [file]);
  const inside = chosen ?? file.symbols.findLast((symbol) => line >= symbol.line && line <= symbol.end) ?? null;
  return (
    <div className="grid gap-6 2xl:grid-cols-[minmax(0,1fr)_17rem]">
      <div className="min-w-0">
        <div className="mb-3">
          <h2 className="font-mono text-base font-semibold tracking-normal [overflow-wrap:anywhere]">{file.path}</h2>
          <p className="text-sm text-soft">
            {count(file.lines, "line")}, {count(file.symbols.length, "function or class", "functions and classes")}
            {file.test ? ", a test" : ""}
          </p>
        </div>
        <section
          // biome-ignore lint/a11y/noNoninteractiveTabindex: long code must be scrollable with the keyboard
          tabIndex={0}
          aria-label={`Code of ${file.path}`}
          className="@container max-h-[70dvh] overflow-auto rounded-box border border-line bg-card py-3"
        >
          <ol className="w-max min-w-full font-mono text-[0.8125rem] leading-6">
            {rows.map((row, index) => {
              const number = index + 1;
              const within = inside && number >= inside.line && number <= inside.end;
              const step = words ? steps.get(number) : undefined;
              return (
                <li key={number} ref={number === line ? target : undefined}>
                  {step && (
                    <Sentence step={step} indent={row[0]?.text.search(/\S|$/) ?? 0} fresh={fresh.get(number) ?? []} project={project} />
                  )}
                  <div className={`flex pr-6 ${number === line ? "bg-marked" : ""}`}>
                    <span
                      aria-hidden="true"
                      className={`w-14 shrink-0 border-r-2 pr-3 text-right select-none ${number === line ? "text-ink" : "text-soft"} ${within ? "border-marker" : "border-transparent"}`}
                    >
                      {number}
                    </span>
                    <code className="pl-3 whitespace-pre">
                      {row.length
                        ? row.map((token, part) => (
                            <span key={part} className={token.kind && `code-${token.kind}`}>
                              {token.text}
                            </span>
                          ))
                        : " "}
                    </code>
                  </div>
                </li>
              );
            })}
          </ol>
        </section>
        <div className="mt-5">
          <AskMe
            project={project}
            wishes={[
              { text: "Quiz me on this file", wish: { mode: "quiz", count: 5, about: file.path } },
              { text: "Let me explain it", wish: { mode: "open", count: 2, about: file.path } },
            ]}
          />
        </div>
      </div>
      <aside className="grid content-start gap-6 sm:grid-cols-2 2xl:grid-cols-1">
        {file.symbols.length > 0 && (
          <div>
            <h3 className="mb-1 font-sans text-sm font-medium tracking-normal text-soft">In this file</h3>
            <ul className="max-h-60 overflow-y-auto">
              {file.symbols.map((symbol) => (
                <li key={symbol.id}>
                  <button
                    type="button"
                    aria-pressed={inside === symbol}
                    onClick={() => setChosen(symbol)}
                    className={`min-h-8 w-full truncate rounded px-2 text-left font-mono text-[0.8125rem] ${inside === symbol ? "bg-sunk font-medium" : "hover:bg-sunk"}`}
                  >
                    {symbol.name}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
        {inside && <SymbolInfo symbol={inside} project={project} />}
        {file.steps.some((step) => step.ideas.length) && (
          <div>
            <h3 className="mb-1 font-sans text-sm font-medium tracking-normal text-soft">Learn from this file</h3>
            <ul className="grid gap-1.5 text-[0.9375rem]">
              {[...new Set(file.steps.flatMap((step) => step.ideas))].map((id) => (
                <li key={id}>
                  <LessonLink project={project} id={id} />
                </li>
              ))}
            </ul>
          </div>
        )}
      </aside>
    </div>
  );
}

function CodePlace() {
  const { id, overview } = useProject();
  const [words, setWords] = useState(true);
  const asked = useSearchParams();
  const [search, setSearch] = useState("");
  const { data: files, error, mutate } = useApi<FileHead[]>(`/projects/${id}/files`, { revalidateOnFocus: false });
  // The file that one should read first. If nobody knows, one with many functions says more about a project than its settings.
  const most = files
    ?.filter((file) => !file.test)
    .reduce<FileHead | null>((best, file) => (!best || file.symbols > best.symbols ? file : best), null);
  const path = asked.get("path") ?? overview.guide?.first[0]?.path ?? most?.path ?? files?.[0]?.path ?? "";
  const file = useApi<CodeFile>(path ? `/projects/${id}/file?path=${encodeURIComponent(path)}` : null, { revalidateOnFocus: false });
  const found = useMemo(() => tree((files ?? []).filter((one) => one.path.toLowerCase().includes(search.toLowerCase()))), [files, search]);
  if (!files) return <Waiting error={error} retry={() => mutate()} />;
  return (
    <div className="grid gap-8 md:grid-cols-[15rem_minmax(0,1fr)]">
      <div>
        <input
          type="search"
          aria-label="Search files"
          placeholder={`Search ${count(files.length, "file")}`}
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          className={`${inputLook} mb-3`}
        />
        <nav aria-label="Files" className="max-h-72 overflow-y-auto md:max-h-[calc(100dvh-14rem)]">
          <FolderView key={search ? "found" : "all"} folder={found} project={id} chosen={path} open={!!search || files.length < 25} />
        </nav>
      </div>
      {file.data ? (
        <div className="min-w-0">
          {overview.learn ? (
            <label className="mb-4 inline-flex min-h-10 items-center gap-2.5">
              <input
                type="checkbox"
                checked={words}
                onChange={(event) => setWords(event.target.checked)}
                className="size-4.5 accent-(--link)"
              />
              Explain each line in plain words
            </label>
          ) : (
            <ImportAgain>what each line does, in plain words</ImportAgain>
          )}
          <CodeView
            key={`${path}:${asked.get("line")}`}
            file={file.data}
            line={Number(asked.get("line")) || 0}
            project={id}
            words={words}
          />
        </div>
      ) : (
        <Waiting error={file.error} retry={() => file.mutate()} />
      )}
    </div>
  );
}

export default function CodePage() {
  return (
    <>
      <PageTitle title="Code">What each line does, what each function uses, and what uses it. Passwords and keys were removed.</PageTitle>
      <Suspense>
        <CodePlace />
      </Suspense>
    </>
  );
}
