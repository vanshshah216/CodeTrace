"use client";

import Link from "next/link";
import { useState } from "react";
import { AskMe } from "@/components/practise";
import { useProject } from "@/components/project";
import { Card, CoverageBar, codeLink, LinkButton, PageTitle, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { calendar } from "@/lib/days";
import { count, day, skill } from "@/lib/text";
import type { Course, Covered, Preparation, Progress } from "@/lib/types";

function Rows({ items, name }: { items: Covered[]; name: (item: Covered) => React.ReactNode }) {
  const [all, setAll] = useState(false);
  const shown = all ? items : items.slice(0, 8);
  return (
    <>
      <table className="w-full">
        <thead className="sr-only">
          <tr>
            <th>Name</th>
            <th>Coverage</th>
            <th>Defended</th>
          </tr>
        </thead>
        <tbody>
          {shown.map((item) => (
            <tr key={item.name} className="border-b border-line last:border-0">
              <td className="w-1/2 max-w-0 truncate py-2.5 pr-4">{name(item)}</td>
              <td className="py-2.5">
                <CoverageBar covered={item} />
              </td>
              <td className="w-24 py-2.5 pl-4 text-right text-sm whitespace-nowrap text-soft tabular-nums">
                {item.defended} of {item.total}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {items.length > 8 && (
        <button type="button" onClick={() => setAll(!all)} className="mt-2 min-h-10 text-link underline underline-offset-3">
          {all ? "Show fewer" : `Show all ${items.length}`}
        </button>
      )}
    </>
  );
}

const result = (one: Progress["days"][number]) => (one.answers ? `${one.right} of ${one.answers} right` : "no answers");

/** Columns for the last three weeks. The line above says what a column means, so it also works with a finger. */
function Days({ days }: { days: Progress["days"] }) {
  const shown = calendar(days);
  const [marked, setMarked] = useState<string>();
  const most = Math.max(...shown.map((one) => one.answers));
  const [first, last] = [shown[0], shown.at(-1)];
  const chosen = shown.find((one) => one.day === marked) ?? shown.findLast((one) => one.answers) ?? last;
  if (!first || !last || !chosen || !most) return null;
  return (
    <figure>
      <figcaption className="mb-4">
        <span className="font-medium">{day(chosen.day)}:</span> {result(chosen)}
        <span className="mt-1 flex flex-wrap gap-x-5 text-sm text-soft">
          <span>
            <span aria-hidden="true" className="mr-2 inline-block size-3 rounded-sm bg-good" />
            right
          </span>
          <span>
            <span aria-hidden="true" className="mr-2 inline-block size-3 rounded-sm border border-good" />
            not right
          </span>
        </span>
      </figcaption>
      <div aria-hidden="true" className="max-w-2xl">
        <p className="pb-0.5 text-sm text-soft tabular-nums">{count(most, "answer")}</p>
        <ul className="flex h-28 items-end border-y border-line" onPointerLeave={() => setMarked(undefined)}>
          {shown.map((one) => (
            <li
              key={one.day}
              onPointerEnter={() => setMarked(one.day)}
              className={`flex h-full min-w-0 flex-1 items-end justify-center px-px ${one.day === marked ? "bg-sunk" : ""}`}
            >
              {one.answers > 0 && (
                <span
                  className="flex w-full max-w-6 flex-col justify-end overflow-hidden rounded-t border border-b-0 border-good"
                  style={{ height: `${Math.max(6, (one.answers / most) * 100)}%` }}
                >
                  <span className="bg-good" style={{ height: `${(one.right / one.answers) * 100}%` }} />
                </span>
              )}
            </li>
          ))}
        </ul>
        <p className="mt-1 flex justify-between text-sm text-soft">
          <span>{day(first.day)}</span>
          <span>{day(last.day)}</span>
        </p>
      </div>
      <details className="mt-2">
        <summary className="w-fit cursor-pointer py-2 text-link underline underline-offset-3">As a table</summary>
        <table className="tabular-nums">
          <thead>
            <tr className="text-left text-sm text-soft">
              <th className="py-1 pr-8 font-normal">Day</th>
              <th className="py-1 pr-8 font-normal">Answers</th>
              <th className="py-1 font-normal">Right</th>
            </tr>
          </thead>
          <tbody>
            {shown
              .filter((one) => one.answers)
              .reverse()
              .map((one) => (
                <tr key={one.day} className="border-t border-line">
                  <td className="py-1.5 pr-8">{day(one.day)}</td>
                  <td className="py-1.5 pr-8">{one.answers}</td>
                  <td className="py-1.5">{one.right}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}

function Share({ name, done, all, href, more }: { name: string; done: number; all: number; href: string; more?: string }) {
  return (
    <li className="border-t border-line py-3">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6">
        <Link href={href} className="font-medium text-link underline-offset-3 hover:underline">
          {name}
        </Link>
        <span className="text-sm text-soft tabular-nums">
          {done} of {all}
          {more}
        </span>
      </div>
      <div aria-hidden="true" className="mt-2 h-2 overflow-hidden rounded-full bg-sunk">
        <div className="h-full bg-good" style={{ width: `${(done / Math.max(1, all)) * 100}%` }} />
      </div>
    </li>
  );
}

/** The course: what was learned, and what should be read again. */
function Learned({ id }: { id: string }) {
  const { data: course } = useApi<Course>(`/projects/${id}/course`);
  const { data: preparation } = useApi<Preparation>(`/projects/${id}/prepare`);
  if (!course) return null;
  const { lessons, cards, weak, next } = course;
  const asked = preparation?.categories.flatMap((category) => category.questions) ?? [];
  const tests = course.chapters.filter((chapter) => chapter.test);
  return (
    <section className="mb-12">
      <h2 className="mb-3 text-2xl">The course</h2>
      <ul>
        <Share name="Lessons finished" done={lessons.done} all={lessons.total} href={`/projects/${id}/learn`} />
        <Share
          name="Flashcards known"
          done={cards.known}
          all={cards.total}
          href={`/projects/${id}/cards`}
          more={cards.again ? `, ${cards.again} to repeat` : ""}
        />
        <Share
          name="Chapter tests passed"
          done={tests.filter((chapter) => chapter.result?.passed).length}
          all={tests.length}
          href={`/projects/${id}/learn`}
        />
        {asked.length > 0 && (
          <Share
            name="Interview questions that you can answer"
            done={asked.filter((question) => question.ready).length}
            all={asked.length}
            href={`/projects/${id}/prepare`}
          />
        )}
      </ul>
      {weak.length > 0 && (
        <div className="mt-5">
          <h3 className="mb-1 text-lg">Worth reading again</h3>
          <p className="mb-2 text-soft">In these lessons, some of your answers weren't right.</p>
          <ul className="grid gap-1">
            {weak.map((lesson) => (
              <li key={lesson.id}>
                <Link href={`/projects/${id}/learn/${lesson.id}`} className="text-link underline underline-offset-3">
                  {lesson.title.replaceAll("`", "")}
                </Link>{" "}
                <span className="text-sm text-soft">
                  {lesson.right} of {lesson.answered} right
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {next && (
        <LinkButton className="mt-5" href={`/projects/${id}/learn/${next.id}`}>
          Go on with the course
        </LinkButton>
      )}
    </section>
  );
}

export default function ProgressPage() {
  const { id } = useProject();
  const { data: progress, error, mutate } = useApi<Progress>(`/projects/${id}/progress?ahead=${-new Date().getTimezoneOffset()}`);
  if (!progress) return <Waiting error={error} retry={() => mutate()} />;
  const { total, skills, files, routes, days } = progress;
  const asked = total.total - total.new;
  return (
    <>
      <PageTitle title="Progress">
        What you have learned, and what you can already defend. Cards and questions come back after 1, 3, 7, 14 and 30 days, because
        knowledge that is repeated with pauses stays.
      </PageTitle>
      <Learned id={id} />
      <h2 className="text-2xl">Questions about your code</h2>
      <p className="mt-1 mb-4 text-soft">A question is defended when your last answer was right.</p>
      <Card className="mb-10">
        <p className="font-display text-3xl font-semibold">
          {total.defended} of {total.total} questions defended
        </p>
        <CoverageBar covered={total} className="my-4 h-3" />
        <ul className="flex flex-wrap gap-x-6 gap-y-1 text-soft">
          <li>
            <span aria-hidden="true" className="mr-2 inline-block size-3 rounded-sm bg-good" />
            {total.defended} defended
          </li>
          <li>
            <span aria-hidden="true" className="mr-2 inline-block size-3 rounded-sm bg-bad" />
            {total.weak} weak
          </li>
          <li>
            <span aria-hidden="true" className="mr-2 inline-block size-3 rounded-sm border border-line bg-sunk" />
            {total.new} not asked yet
          </li>
          {total.due > 0 && <li>{total.due} due again</li>}
        </ul>
        <div className="mt-6">
          <AskMe
            project={id}
            wishes={[
              ...(total.weak + total.due > 0
                ? [{ text: "Repeat weak and due questions", wish: { mode: "weak", count: 10 } as const }]
                : []),
              { text: asked ? "New questions" : "Start a quiz", wish: { mode: "quiz", count: 10 } },
            ]}
          />
        </div>
      </Card>
      {days.length > 0 && (
        <section className="mb-10">
          <h2 className="mb-2 text-xl">The last three weeks</h2>
          <Days days={days} />
        </section>
      )}
      <section className="mb-10">
        <h2 className="mb-2 text-xl">By topic</h2>
        <Rows items={skills} name={(item) => skill(item.name)} />
      </section>
      <div className="grid gap-10 lg:grid-cols-2">
        {routes.length > 0 && (
          <section>
            <h2 className="mb-2 text-xl">By request</h2>
            <Rows
              items={routes}
              name={(item) => (
                <Link
                  href={`/projects/${id}/requests?route=${encodeURIComponent(item.name)}`}
                  className="font-mono text-[0.8125rem] text-link underline-offset-3 hover:underline"
                >
                  {item.name.replace("route::", "")}
                </Link>
              )}
            />
          </section>
        )}
        {files.length > 0 && (
          <section>
            <h2 className="mb-2 text-xl">By file</h2>
            <Rows
              items={files}
              name={(item) => (
                <Link
                  href={codeLink(id, item.name)}
                  title={item.name}
                  className="font-mono text-[0.8125rem] text-link underline-offset-3 hover:underline"
                >
                  {item.name.split("/").pop()}
                </Link>
              )}
            />
          </section>
        )}
      </div>
      {!asked && (
        <p className="mt-8 text-soft">{count(total.total, "question")} are waiting. Your first answers will show where you stand.</p>
      )}
    </>
  );
}
