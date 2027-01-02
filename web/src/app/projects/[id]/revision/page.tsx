"use client";

import Link from "next/link";
import { useState } from "react";
import { Proof, Prose, Spoken } from "@/components/blocks";
import { Deck } from "@/components/cards";
import { useProject } from "@/components/project";
import { LinkButton, PageTitle, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { count, spoken } from "@/lib/text";
import type { Revision } from "@/lib/types";

const PLACES = [
  ["talk", "Explain your project"],
  ["flow", "One way through it"],
  ["tools", "Technologies"],
  ["likely", "Likely questions"],
  ["limits", "Limits"],
  ["ideas", "Ideas"],
  ["hard", "Difficult cards"],
] as const;

function Talks({ talks, project, refresh }: { talks: Revision["talks"]; project: string; refresh: () => Promise<unknown> }) {
  const [minutes, setMinutes] = useState(1);
  const talk = talks.find((one) => one.minutes === minutes) ?? talks[0];
  if (!talk) return null;
  return (
    <>
      <div className="mb-4 flex flex-wrap gap-2">
        {talks.map((one) => (
          <button
            key={one.minutes}
            type="button"
            aria-pressed={one.minutes === minutes}
            onClick={() => setMinutes(one.minutes)}
            className={`min-h-10 rounded-lg border px-3.5 ${one.minutes === minutes ? "border-ink bg-marked" : "border-line bg-card hover:border-soft"}`}
          >
            In {count(one.minutes, "minute")}
          </button>
        ))}
      </div>
      <p className="mb-4 text-soft">
        {talk.gaps
          ? `What your project itself can tell takes about ${spoken(talk.seconds)}. ${talk.gaps === 1 ? "One part is" : `${talk.gaps} parts are`} missing: fill in what only you know, then it gets as long as it should be.`
          : `Takes about ${spoken(talk.seconds)} aloud. Say it in your own words, and not by heart.`}
      </p>
      <Spoken key={minutes} answer={talk.answer} project={project} refresh={refresh} />
    </>
  );
}

export default function RevisionPage() {
  const { id } = useProject();
  const { data, error, mutate } = useApi<Revision>(`/projects/${id}/revision`, { revalidateOnFocus: false });
  if (!data) return <Waiting error={error} retry={() => mutate()} />;
  const there: Record<(typeof PLACES)[number][0], boolean> = {
    talk: true,
    flow: data.flow.length > 0,
    tools: data.technologies.length > 0,
    likely: data.likely.length > 0,
    limits: data.limits.length > 0,
    ideas: data.ideas.length > 0,
    hard: data.hard.length > 0,
  };
  const heading = "mb-4 text-2xl";
  return (
    <div className="max-w-3xl">
      <PageTitle title="Last-minute revision">
        For the evening before, or the train ride. Only what you need to have ready, in an order that fits into half an hour.
      </PageTitle>
      <nav aria-label="On this page" className="mb-10 flex flex-wrap gap-x-5 border-y border-line">
        {PLACES.filter(([place]) => there[place]).map(([place, name]) => (
          <a key={place} href={`#${place}`} className="inline-flex min-h-11 items-center text-link underline-offset-3 hover:underline">
            {name}
          </a>
        ))}
      </nav>
      <div className="grid grid-cols-1 gap-14 *:min-w-0">
        <section id="talk">
          <h2 className={heading}>Explain your project</h2>
          <Talks talks={data.talks} project={id} refresh={() => mutate()} />
        </section>
        {there.flow && (
          <section id="flow">
            <h2 className={heading}>One way through the whole project</h2>
            <ol className="grid grid-cols-1 gap-2.5">
              {data.flow.map((step, index) => (
                <li key={index} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3">
                  <span aria-hidden="true" className="grid size-7 place-items-center rounded-full bg-sunk text-sm font-medium">
                    {index + 1}
                  </span>
                  <p>
                    <Prose text={step.text} />
                    <Proof places={step.evidence} project={id} />
                  </p>
                </li>
              ))}
            </ol>
          </section>
        )}
        {there.tools && (
          <section id="tools">
            <h2 className={heading}>What it is built with, and why</h2>
            <dl>
              {data.technologies.map((tool) => (
                <div key={tool.name} className="border-t border-line py-3.5">
                  <dt className="flex flex-wrap items-baseline gap-x-3">
                    {tool.lesson ? (
                      <Link
                        href={`/projects/${id}/learn/${tool.lesson}`}
                        className="text-lg font-semibold text-link underline-offset-3 hover:underline"
                      >
                        {tool.name}
                      </Link>
                    ) : (
                      <span className="text-lg font-semibold">{tool.name}</span>
                    )}
                    <span className="text-soft">{tool.purpose}</span>
                  </dt>
                  <dd>
                    <Prose text={tool.what} />
                  </dd>
                  <dd className="mt-1">
                    <span className="font-medium">Your reason: </span>
                    {tool.reason ? (
                      <Prose text={tool.reason} />
                    ) : (
                      <Link href={`/projects/${id}/decisions`} className="text-link underline underline-offset-3">
                        write it down before they ask
                      </Link>
                    )}
                  </dd>
                  {tool.cost && (
                    <dd className="mt-1">
                      <span className="font-medium">Its drawback: </span>
                      <Prose text={tool.cost} />
                    </dd>
                  )}
                </div>
              ))}
            </dl>
          </section>
        )}
        {there.likely && (
          <section id="likely">
            <h2 className="text-2xl">The most likely questions</h2>
            <p className="mt-1 mb-3 text-soft">Say your answer aloud, then open it and compare.</p>
            <ul className="border-t border-line">
              {data.likely.map((question) => (
                <li key={question.id} className="border-b border-line">
                  <details>
                    <summary className="py-3 font-medium">
                      <Prose text={question.prompt} />
                    </summary>
                    <div className="grid grid-cols-1 gap-3 pb-5 pl-4">
                      {question.answer.map((part, index) => (
                        <p key={index} className={part.basis === "you" ? "text-soft" : ""}>
                          {part.basis === "you" && <span className="font-medium text-link">Still missing: </span>}
                          <Prose text={part.text} />
                        </p>
                      ))}
                      <Link href={`/projects/${id}/prepare/${question.id}`} className="text-link underline underline-offset-3">
                        The whole preparation for this question
                      </Link>
                    </div>
                  </details>
                </li>
              ))}
            </ul>
          </section>
        )}
        {there.limits && (
          <section id="limits">
            <h2 className={heading}>Limits, and what you would do next</h2>
            <ul className="grid list-disc gap-2 pl-5">
              {data.limits.map((limit, index) => (
                <li key={index}>
                  {limit.basis === "better" && <span className="font-medium text-warn">Better: </span>}
                  {limit.basis === "you" && <span className="font-medium text-link">Only you know: </span>}
                  <Prose text={limit.text} />
                  <Proof places={limit.evidence ?? []} project={id} />
                </li>
              ))}
            </ul>
          </section>
        )}
        {there.ideas && (
          <section id="ideas">
            <h2 className={heading}>The ideas that your project uses</h2>
            <dl className="grid grid-cols-1 gap-x-10 gap-y-6 sm:grid-cols-2">
              {data.ideas.map((idea) => (
                <div key={idea.id}>
                  <dt>
                    <Link href={`/projects/${id}/learn/${idea.id}`} className="font-semibold text-link underline-offset-3 hover:underline">
                      {idea.title}
                    </Link>
                  </dt>
                  {idea.remember.map((point) => (
                    <dd key={point} className="mt-1 text-[0.9375rem]">
                      <Prose text={point} />
                    </dd>
                  ))}
                </div>
              ))}
            </dl>
          </section>
        )}
        {there.hard && (
          <section id="hard">
            <h2 className={heading}>Cards that you didn't know</h2>
            <Deck cards={data.hard} project={id} />
          </section>
        )}
        <div className="flex flex-wrap gap-3 border-t border-line pt-6">
          <LinkButton look="main" href={`/projects/${id}/practice`}>
            One last mock interview
          </LinkButton>
          <LinkButton href={`/projects/${id}/prepare`}>All questions</LinkButton>
        </div>
      </div>
    </div>
  );
}
