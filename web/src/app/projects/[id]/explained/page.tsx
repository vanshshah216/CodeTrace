"use client";

import Link from "next/link";
import { useState } from "react";
import { AskMe, type Wish } from "@/components/practise";
import { useProject } from "@/components/project";
import { Address, Button, Card, codeLink, Evidence, inputLook, LinkButton, PageTitle, Rich } from "@/components/ui";
import { count, short, split, summarize } from "@/lib/text";
import type { Guide, Screen } from "@/lib/types";

const CONTENTS = [
  ["works", "How it works"],
  ["example", "One way through it"],
  ["pages", "Every page"],
  ["parts", "Every part of the code"],
  ["start", "How to start it"],
  ["first", "What to read first"],
] as const;

// 24 pixels high, so that a finger hits the right one
const SMALL_LINK = "inline-block py-0.5 font-mono text-[0.8125rem] leading-5 text-link underline-offset-3 hover:underline";

function Place({ project, path, line, text }: { project: string; path: string; line?: number; text?: string }) {
  return (
    <Link href={codeLink(project, path, line)} title={path} className={SMALL_LINK}>
      {text ?? <Address text={path} />}
    </Link>
  );
}

function Works({ guide, project }: { guide: Guide; project: string }) {
  return (
    <div className="grid gap-10">
      {guide.story.map((section) => (
        <div key={section.id} className="grid gap-x-8 gap-y-3 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <div>
            <h3 className="mb-2 text-lg">{section.title}</h3>
            <div className="grid gap-2.5">
              {section.text.map((sentence) => (
                <p key={sentence}>
                  <Rich text={sentence} />
                </p>
              ))}
            </div>
            {section.skill && (
              <div className="mt-4">
                <AskMe project={project} wishes={[{ text: "Ask me about this", wish: { mode: "quiz", count: 5, skill: section.skill } }]} />
              </div>
            )}
          </div>
          <div className="self-start">
            <Evidence places={section.evidence} project={project} />
          </div>
        </div>
      ))}
    </div>
  );
}

function Example({ example, project }: { example: NonNullable<Guide["example"]>; project: string }) {
  const wish: Wish = { mode: "open", count: 1, about: example.about };
  return (
    <Card>
      <p className="mb-5 font-mono font-medium">
        <Address text={example.name} />
      </p>
      <ol className="grid gap-5">
        {example.steps.map((step, index) => (
          <li key={step.text} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3">
            <span aria-hidden="true" className="grid size-7 place-items-center rounded-full bg-sunk text-sm font-medium">
              {index + 1}
            </span>
            <div className="grid gap-2">
              <p className="pt-0.5">
                <Rich text={step.text} />
              </p>
              <Evidence places={step.evidence} project={project} />
            </div>
          </li>
        ))}
      </ol>
      <p className="mt-6 mb-3 text-soft">Now close your eyes and tell it once in your own words. Then write it down here.</p>
      <AskMe project={project} wishes={[{ text: "Let me explain it", wish }]} />
    </Card>
  );
}

function Uses({ screen, project }: { screen: Screen; project: string }) {
  const rows = [
    ["Shows", screen.shows.map((id) => split(id).name)],
    ["Reads", screen.reads],
    ["Changes", screen.changes],
  ] as const;
  return (
    <dl className="grid gap-1.5 text-[0.9375rem]">
      {rows
        .filter(([, names]) => names.length)
        .map(([term, names]) => (
          <div key={term} className="grid grid-cols-[5rem_minmax(0,1fr)] gap-x-2">
            <dt className="text-soft">{term}</dt>
            <dd>
              <Rich text={names.map((name) => `\`${name}\``).join(", ")} />
            </dd>
          </div>
        ))}
      {screen.sends.length > 0 && (
        <div className="grid grid-cols-[5rem_minmax(0,1fr)] gap-x-2">
          <dt className="text-soft">Can send</dt>
          <dd className="grid justify-items-start">
            {screen.sends.map((id) => (
              <Link key={id} href={`/projects/${project}/requests?route=${encodeURIComponent(id)}`} className={SMALL_LINK}>
                <Address text={id.replace("route::", "")} />
              </Link>
            ))}
          </dd>
        </div>
      )}
      {!rows.some(([, names]) => names.length) && !screen.sends.length && <p className="text-soft">Nothing else of your project.</p>}
    </dl>
  );
}

function Pages({ screens, project }: { screens: Screen[]; project: string }) {
  const [all, setAll] = useState(false);
  const shown = all || screens.length <= 16 ? screens : screens.slice(0, 12);
  return (
    <>
      <ul className="border-t border-line">
        {shown.map((screen) => (
          <li key={screen.address} className="grid gap-x-8 gap-y-2 border-b border-line py-4 md:grid-cols-[minmax(0,17rem)_minmax(0,1fr)]">
            <div>
              <h3 className="font-mono text-base font-medium tracking-normal [overflow-wrap:anywhere]">
                <Address text={screen.address} />
              </h3>
              <Place project={project} path={split(screen.component).path} text={split(screen.component).name} />
              {screen.also.length > 0 && <p className="mt-1 text-sm text-soft">Also at {screen.also.join(", ")}</p>}
            </div>
            <Uses screen={screen} project={project} />
          </li>
        ))}
      </ul>
      {screens.length > shown.length && (
        <Button className="mt-4" onClick={() => setAll(true)}>
          Show all {count(screens.length, "page")}
        </Button>
      )}
    </>
  );
}

function Parts({ parts, project }: { parts: Guide["parts"]; project: string }) {
  const [search, setSearch] = useState("");
  const wanted = search.trim().toLowerCase();
  const fits = (file: { path: string; text: string }) => `${file.path} ${file.text}`.toLowerCase().includes(wanted);
  const found = parts.map((part) => ({ ...part, files: part.files.filter(fits) })).filter((part) => !wanted || part.files.length);
  return (
    <>
      <input
        type="search"
        aria-label="Search files and what they are for"
        placeholder="Search files and what they are for"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        className={`${inputLook} mb-5 max-w-md`}
      />
      <div className="grid gap-3">
        {found.map((part, index) => (
          <details key={`${part.name}${!!wanted}`} open={!!wanted || index < 2} className="group rounded-box border border-line bg-card">
            <summary className="flex list-none items-baseline gap-3 p-4 marker:hidden [&::-webkit-details-marker]:hidden">
              <span aria-hidden="true" className="font-mono text-soft transition-transform group-open:rotate-90">
                ›
              </span>
              <span className="flex-1">
                <span className="font-medium">{part.name}</span> <span className="text-soft">{part.about}</span>
              </span>
              <span className="shrink-0 text-sm text-soft">{count(part.total, "file")}</span>
            </summary>
            {part.files.length > 0 && (
              <ul className="border-t border-line px-4 sm:pl-10">
                {part.files.map((file) => (
                  <li key={file.path} className="grid gap-0.5 border-b border-line py-3 last:border-0">
                    <Place project={project} path={file.path} />
                    {file.text && (
                      <p className="text-[0.9375rem]">
                        <Rich text={file.text} />
                      </p>
                    )}
                  </li>
                ))}
                {!wanted && part.total > part.files.length && (
                  <li className="py-3 text-sm text-soft">
                    And {count(part.total - part.files.length, "more file", "more files")}, which you find under{" "}
                    <Link href={`/projects/${project}/code`} className="text-link underline underline-offset-3">
                      Code
                    </Link>
                    .
                  </li>
                )}
              </ul>
            )}
          </details>
        ))}
        {!found.length && <p className="text-soft">Nothing here fits “{search}”.</p>}
      </div>
    </>
  );
}

function Start({ guide, project }: { guide: Guide; project: string }) {
  return (
    <div className="grid gap-8 md:grid-cols-2">
      {guide.commands.length > 0 && (
        <div>
          <h3 className="mb-3 text-lg">Commands</h3>
          <dl className="grid gap-3">
            {guide.commands.map((command) => (
              <div key={`${command.folder}${command.run}`}>
                <dt>
                  <code className="rounded bg-sunk px-1.5 py-0.5 text-sm">{command.run}</code>
                  {command.folder && <span className="text-sm text-soft"> in {command.folder}</span>}
                </dt>
                <dd className="mt-1 font-mono text-[0.8125rem] text-soft [overflow-wrap:anywhere]">{command.does}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}
      {guide.settings.length > 0 && (
        <div>
          <h3 className="mb-1 text-lg">Settings it needs</h3>
          <p className="mb-3 text-soft">They are read from outside the code. Only the names are shown here.</p>
          <ul className="grid gap-2.5">
            {guide.settings.map((setting) => (
              <li key={setting.name}>
                <code className="text-sm font-medium [overflow-wrap:anywhere]">{setting.name}</code>
                <span className="block">
                  {setting.places.map((place) => (
                    <span key={place.path} className="mr-3">
                      <Place project={project} path={place.path} line={place.line} text={`${short(place.path)}:${place.line}`} />
                    </span>
                  ))}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default function ExplainedPage() {
  const { id, name, overview } = useProject();
  const { guide } = overview;
  if (!guide) {
    return (
      <PageTitle title="The whole project, explained">
        <p>
          {name} was imported before CodeTrace could explain a whole project. The uploaded file isn't kept, so please import it once more.
          You also get the new questions then.
        </p>
        <div className="mt-5">
          <LinkButton href="/projects/new" look="main">
            Import it again
          </LinkButton>
        </div>
      </PageTitle>
    );
  }
  const has: Record<(typeof CONTENTS)[number][0], boolean> = {
    works: guide.story.length > 0,
    example: !!guide.example,
    pages: guide.screens.length > 0,
    parts: guide.parts.length > 0,
    start: guide.commands.length + guide.settings.length > 0,
    first: guide.first.length > 0,
  };
  return (
    <>
      <PageTitle title="The whole project, explained">
        <p className="text-lg text-ink">{summarize(overview)}</p>
      </PageTitle>
      {guide.about && (
        <figure className="mb-8 max-w-3xl border-l-3 border-(--marker) pl-4">
          <blockquote className="text-lg">{guide.about.text}</blockquote>
          <figcaption className="mt-1.5 text-sm text-soft">
            The project's own words, from {guide.about.path}, line {guide.about.line}
          </figcaption>
        </figure>
      )}
      <nav aria-label="On this page" className="mb-12 flex flex-wrap gap-x-5 gap-y-1">
        {CONTENTS.filter(([part]) => has[part]).map(([part, title]) => (
          <a key={part} href={`#${part}`} className="inline-flex min-h-8 items-center text-link underline underline-offset-3">
            {title}
          </a>
        ))}
      </nav>

      <div className="grid gap-16 [&>section]:scroll-mt-20">
        {has.works && (
          <section id="works">
            <h2 className="mb-1.5 text-2xl">How it works</h2>
            <p className="mb-6 max-w-2xl text-soft">Every sentence comes from your code. Next to it are lines where you can check it.</p>
            <Works guide={guide} project={id} />
          </section>
        )}
        {guide.example && (
          <section id="example">
            <h2 className="mb-1.5 text-2xl">One way through the whole project</h2>
            <p className="mb-6 max-w-2xl text-soft">
              {guide.example.kind === "request" ? "What happens when this request is sent" : "What is behind this page"}, step by step.
            </p>
            <Example example={guide.example} project={id} />
          </section>
        )}
        {has.pages && (
          <section id="pages">
            <h2 className="mb-1.5 text-2xl">Every page</h2>
            <p className="mb-6 max-w-2xl text-soft">What a visitor can open, and what stands behind it.</p>
            <Pages screens={guide.screens} project={id} />
          </section>
        )}
        {has.parts && (
          <section id="parts">
            <h2 className="mb-1.5 text-2xl">Every part of the code</h2>
            <p className="mb-6 max-w-2xl text-soft">What each file is for.</p>
            <Parts parts={guide.parts} project={id} />
          </section>
        )}
        {has.start && (
          <section id="start">
            <h2 className="mb-6 text-2xl">How to start it</h2>
            <Start guide={guide} project={id} />
          </section>
        )}
        {has.first && (
          <section id="first">
            <h2 className="mb-1.5 text-2xl">What to read first</h2>
            <p className="mb-6 max-w-2xl text-soft">If you have half an hour before an interview, read these files in this order.</p>
            <ol className="grid gap-4">
              {guide.first.map((place, index) => (
                <li key={place.path} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3">
                  <span aria-hidden="true" className="grid size-7 place-items-center rounded-full bg-sunk text-sm font-medium">
                    {index + 1}
                  </span>
                  <div>
                    <Place project={id} path={place.path} line={place.line} />
                    <p>
                      <Rich text={place.text} />
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </section>
        )}
      </div>
    </>
  );
}
