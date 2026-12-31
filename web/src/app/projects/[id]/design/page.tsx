"use client";

import Link from "next/link";
import { Architecture } from "@/components/architecture";
import { LessonLink, useLessons, Way } from "@/components/learn";
import { LoadCalculator } from "@/components/load";
import { AskMe } from "@/components/practise";
import { ImportAgain, useProject } from "@/components/project";
import { Address, Evidence, PageTitle, Rich } from "@/components/ui";
import { count, list, summarize } from "@/lib/text";
import type { Design, Learned } from "@/lib/types";

const CONTENTS = [
  ["does", "What it has to do"],
  ["numbers", "Rough numbers"],
  ["parts", "The parts"],
  ["tight", "The first bottlenecks"],
  ["missing", "What isn't there yet"],
  ["say", "Say it yourself"],
] as const;

function Things({ things, project }: { things: Design["things"]; project: string }) {
  const by = (uses: Design["things"][number]["read"]) =>
    uses.length === 0 ? (
      <span className="text-soft">Not seen</span>
    ) : (
      <ul className="grid gap-1">
        {uses.slice(0, 4).map((use) => (
          <li key={`${use.kind}${use.name}`} className="font-mono text-[0.8125rem]">
            <Address text={use.name} />
            {use.kind === "page" && <span className="font-sans text-soft"> (page)</span>}
          </li>
        ))}
        {uses.length > 4 && <li className="text-sm text-soft">and {uses.length - 4} more</li>}
      </ul>
    );
  return (
    <>
      <div className="overflow-x-auto rounded-box border border-line bg-card">
        <table className="w-full min-w-[36rem] text-left">
          <thead>
            <tr className="border-b border-line text-sm text-soft [&>th]:px-4 [&>th]:py-2.5 [&>th]:font-medium">
              <th scope="col">What it keeps</th>
              <th scope="col">Who reads it</th>
              <th scope="col">Who changes it</th>
            </tr>
          </thead>
          <tbody>
            {things.map((thing) => (
              <tr key={thing.name} className="border-b border-line align-top last:border-0 [&>*]:px-4 [&>*]:py-3">
                <th scope="row" className="font-mono text-[0.9375rem] font-medium [overflow-wrap:anywhere]">
                  {thing.name}
                </th>
                <td>{by(thing.read)}</td>
                <td>{by(thing.changed)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3">
        <Link href={`/projects/${project}/requests`} className="text-link underline underline-offset-3">
          See every request, step by step
        </Link>
      </p>
    </>
  );
}

function Parts({ parts, project }: { parts: Design["parts"]; project: string }) {
  return (
    <ul className="grid gap-4">
      {parts.map((part) => (
        <li key={part.id} className="rounded-box border border-line bg-card p-5 sm:p-6">
          <h3 className="mb-1.5 text-lg">
            <Rich text={part.name} />
          </h3>
          <p>
            <Rich text={part.text} />
          </p>
          <dl className="my-4 grid gap-x-8 gap-y-4 md:grid-cols-2">
            <div>
              <dt className="text-sm font-medium text-soft">If it stops</dt>
              <dd className="mt-0.5">
                <Rich text={part.fails} />
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-soft">If many people come</dt>
              <dd className="mt-0.5">
                <Rich text={part.grows} />
              </dd>
            </div>
          </dl>
          <Evidence places={part.evidence} project={project} most={2} />
          <p className="mt-3 text-[0.9375rem]">
            <span className="text-soft">Learn more: </span>
            <LessonLink project={project} id={part.idea} />
          </p>
        </li>
      ))}
    </ul>
  );
}

function Tight({ tight, project }: { tight: Design["tight"]; project: string }) {
  return (
    <ul className="grid gap-8">
      {tight.map((one) => (
        <li key={`${one.title}${one.text}`} className="grid gap-x-8 gap-y-3 md:grid-cols-2">
          <div>
            <h3 className="mb-1 text-lg">{one.title}</h3>
            <p>
              <Rich text={one.text} />
            </p>
            <p className="mt-2">
              <span className="font-medium">Better: </span>
              <Rich text={one.better} />
            </p>
            <p className="mt-2 text-[0.9375rem]">
              <span className="text-soft">Learn more: </span>
              <LessonLink project={project} id={one.idea} />
            </p>
          </div>
          <div className="self-start">
            <Evidence places={one.evidence} project={project} most={3} />
          </div>
        </li>
      ))}
    </ul>
  );
}

const HABITS = new Set(["parts", "numbers"]); // ways to think, not parts that can be missing

/** Ideas of system design that weren't found. Most projects don't need them, but one should know when they are needed. */
function Missing({ learned, project }: { learned: Learned[]; project: string }) {
  const { data } = useLessons();
  const found = new Set(learned.filter((one) => one.state === "found").map((one) => one.id));
  const missing =
    data?.ideas.filter((one) => (one.group === "design" || one.id === "indexes") && !HABITS.has(one.id) && !found.has(one.id)) ?? [];
  return (
    <dl className="border-t border-line">
      {missing.map((lesson) => (
        <div key={lesson.id} className="grid gap-x-8 gap-y-1 border-b border-line py-4 md:grid-cols-[minmax(0,17rem)_minmax(0,1fr)]">
          <dt className="font-medium">
            <LessonLink project={project} id={lesson.id} whole />
          </dt>
          <dd>
            <Rich text={lesson.gist} />
            <span className="mt-1 block text-soft">
              <Rich text={lesson.when} />
            </span>
          </dd>
        </div>
      ))}
    </dl>
  );
}

export default function DesignPage() {
  const { id, overview, questions } = useProject();
  const { learn, routes } = overview;
  if (!learn) {
    return (
      <>
        <PageTitle title="System design">How the big parts fit together, and what happens when many people come.</PageTitle>
        <ImportAgain>the system design of your project</ImportAgain>
        <h2 className="mb-4 text-2xl">Rough numbers</h2>
        <LoadCalculator />
      </>
    );
  }
  const { things, parts, tight, busiest } = learn.design;
  const has = {
    does: things.length > 0,
    numbers: true,
    parts: parts.length > 0,
    tight: tight.length > 0,
    missing: true,
    say: !!questions.open,
  };
  return (
    <>
      <PageTitle title="System design">
        <p className="text-lg text-ink">
          <Rich
            text={
              parts.length > 1
                ? `The big parts that were found are ${list(
                    parts.map((part) => part.name.replace(/^The /, "the ").replace(/^A /, "a ")),
                    8,
                  )}.`
                : summarize(overview)
            }
          />
        </p>
        <p className="mt-2">This page goes through your project in the order in which people talk about a system design in an interview.</p>
      </PageTitle>
      <nav aria-label="On this page" className="mb-12 flex flex-wrap gap-x-5 gap-y-1">
        {CONTENTS.filter(([part]) => has[part]).map(([part, title]) => (
          <a key={part} href={`#${part}`} className="inline-flex min-h-8 items-center text-link underline underline-offset-3">
            {title}
          </a>
        ))}
      </nav>
      <div className="grid gap-16 [&>section]:min-w-0 [&>section]:scroll-mt-20">
        {has.does && (
          <section id="does">
            <h2 className="mb-1.5 text-2xl">What it has to do</h2>
            <p className="mb-6 max-w-2xl text-soft">
              Begin with this in an interview, before you draw anything. Your project keeps {count(things.length, "kind")} of things. Only
              what a page or request does for certain is listed.
            </p>
            <Things things={things} project={id} />
          </section>
        )}
        <section id="numbers">
          <h2 className="mb-1.5 text-2xl">Rough numbers</h2>
          <p className="mb-6 max-w-2xl text-soft">
            {things.length > 0 ? "Then ask" : "In an interview, first ask"} how many people will use it. Change the numbers and see how the
            answer changes. Learn more: <LessonLink project={id} id="numbers" />
          </p>
          {busiest && (
            <p className="mb-4 max-w-2xl">
              <Rich
                text={`The page that reads most is \`${busiest.page}\`: ${list(
                  busiest.reads.map((name) => `\`${name}\``),
                  6,
                )}.`}
              />
            </p>
          )}
          <LoadCalculator trips={busiest?.reads.length} />
        </section>
        {has.parts && (
          <section id="parts">
            <h2 className="mb-1.5 text-2xl">The parts</h2>
            <p className="mb-6 max-w-2xl text-soft">What each one does, what happens without it, and how it grows.</p>
            {parts.length > 1 && (
              <div className="mb-6">
                <Way stops={parts.slice(0, 3).map((part) => part.name)} />
              </div>
            )}
            <Parts parts={parts} project={id} />
            {routes.length > 0 && (
              <div className="mt-8">
                <h3 className="mb-3 text-lg">How they are connected</h3>
                <Architecture overview={overview} />
              </div>
            )}
          </section>
        )}
        {has.tight && (
          <section id="tight">
            <h2 className="mb-1.5 text-2xl">The first bottlenecks</h2>
            <p className="mb-6 max-w-2xl text-soft">Places in your code that could become slow or unreliable when many people come.</p>
            <Tight tight={tight} project={id} />
          </section>
        )}
        <section id="missing">
          <h2 className="mb-1.5 text-2xl">What isn't there yet</h2>
          <p className="mb-6 max-w-2xl text-soft">
            These parts of large systems weren't found in your code. That is fine for most projects. Know when you would need them.
          </p>
          <Missing learned={learn.ideas} project={id} />
        </section>
        {has.say && (
          <section id="say">
            <h2 className="mb-1.5 text-2xl">Say it yourself</h2>
            <p className="mb-4 max-w-2xl text-soft">The questions are about your project, with the points of a good answer afterwards.</p>
            <AskMe project={id} wishes={[{ text: "Practise system design", wish: { mode: "design", count: 2 } }]} />
          </section>
        )}
      </div>
    </>
  );
}
