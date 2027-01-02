"use client";

import { Check, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useDeferredValue, useMemo, useState } from "react";
import { Prose } from "@/components/blocks";
import { useLessons } from "@/components/learn";
import { ImportAgain, useProject } from "@/components/project";
import { Card, inputLook, LinkButton, PageTitle, Rich, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { find, type Word, words } from "@/lib/learn";
import { count } from "@/lib/text";
import type { Chapter, Course, CourseLesson } from "@/lib/types";

const STATES = { new: "", started: "Started", again: "Read it again", done: "Done" };

function LessonRow({ lesson, project }: { lesson: CourseLesson; project: string }) {
  return (
    <li className="border-t border-line">
      <Link href={`/projects/${project}/learn/${lesson.id}`} className="group flex items-start gap-3.5 py-3">
        <span
          aria-hidden="true"
          className={`mt-1 grid size-5 shrink-0 place-items-center rounded-full border ${
            lesson.state === "done"
              ? "border-good bg-good text-card"
              : lesson.state === "again"
                ? "border-warn text-warn"
                : lesson.state === "started"
                  ? "border-ink"
                  : "border-line"
          }`}
        >
          {lesson.state === "done" && <Check className="size-3.5" />}
          {lesson.state === "again" && <RotateCcw className="size-3" />}
          {lesson.state === "started" && <span className="size-2 rounded-full bg-ink" />}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-medium text-link underline-offset-3 group-hover:underline">
            <Prose text={lesson.title} />
          </span>
          <span className="block text-[0.9375rem] text-soft">
            <Prose text={lesson.gist} />
          </span>
        </span>
        <span className={`shrink-0 pt-0.5 text-right text-sm ${lesson.state === "again" ? "text-warn" : "text-soft"}`}>
          {STATES[lesson.state] || `${lesson.minutes} min`}
        </span>
      </Link>
    </li>
  );
}

function testText({ result }: Chapter): string {
  if (!result) return "Chapter test";
  if (!result.finished) return `Go on with the test, ${result.answered} of ${result.total}`;
  return result.passed ? `Test passed, ${result.right} of ${result.total}` : `Test: ${result.right} of ${result.total}, try again`;
}

function ChapterBox({ chapter, number, open, project }: { chapter: Chapter; number?: number; open: boolean; project: string }) {
  return (
    <li className="relative grid grid-cols-[2.25rem_minmax(0,1fr)] gap-x-4 pb-3 sm:gap-x-5">
      {number && (
        <>
          <span aria-hidden="true" className="absolute top-9 bottom-0 left-[1.0625rem] w-0.5 bg-line" />
          <span
            aria-hidden="true"
            className={`relative grid size-9 place-items-center rounded-full border-2 font-display font-semibold ${
              chapter.complete ? "border-good bg-good text-card" : open ? "border-ink bg-marker text-[#14181f]" : "border-line bg-card"
            }`}
          >
            {chapter.complete ? <Check className="size-4.5" /> : number}
          </span>
        </>
      )}
      <details open={open} className={`group min-w-0 pb-5 ${number ? "" : "col-span-2"}`}>
        <summary className="flex list-none flex-wrap items-baseline justify-between gap-x-5 gap-y-0.5 pt-1 [&::-webkit-details-marker]:hidden">
          <h2 className="text-xl underline-offset-4 group-hover:underline sm:text-[1.375rem]">{chapter.title}</h2>
          <span className="text-sm text-soft tabular-nums">
            {chapter.complete ? "Complete" : chapter.test ? `${chapter.done} of ${chapter.total} lessons` : count(chapter.total, "lesson")}
          </span>
          <span className="w-full text-soft">{chapter.gist}</span>
        </summary>
        <ul className="mt-3">
          {chapter.lessons.map((lesson) => (
            <LessonRow key={lesson.id} lesson={lesson} project={project} />
          ))}
        </ul>
        {chapter.test && (
          <div className="border-t border-line pt-4">
            <LinkButton href={`/projects/${project}/tests/${chapter.id}`} className={chapter.result?.passed ? "text-good" : ""}>
              {testText(chapter)}
            </LinkButton>
          </div>
        )}
      </details>
    </li>
  );
}

function WordList({ found, project }: { found: Word[]; project: string }) {
  return (
    <dl className="grid gap-x-8 md:grid-cols-2">
      {found.map(({ word, meaning, lesson }) => (
        <div key={word} className="border-b border-line py-2.5">
          <dt className="font-medium">
            {word}
            <Link
              href={`/projects/${project}/learn/${lesson.id}`}
              className="ml-3 text-sm font-normal text-link underline underline-offset-3"
            >
              {lesson.title.split(":")[0]}
            </Link>
          </dt>
          <dd>
            <Rich text={meaning} />
          </dd>
        </div>
      ))}
    </dl>
  );
}

function Found({ course, text, project }: { course: Course; text: string; project: string }) {
  const { data } = useLessons();
  const found = useMemo(() => (data ? find(data.ideas, text).words : []), [data, text]);
  const wanted = text.toLowerCase();
  const ideas = new Set(data ? find(data.ideas, text).lessons.map((one) => one.id) : []);
  const fits = (one: CourseLesson) => `${one.title} ${one.gist}`.replaceAll("`", "").toLowerCase().includes(wanted);
  const lessons = course.chapters
    .flatMap((chapter) => chapter.lessons)
    .filter((one) => fits(one) || ideas.has(one.id))
    .sort((a, b) => Number(fits(b)) - Number(fits(a)));
  if (!found.length && !lessons.length) return <p className="text-soft">Nothing here explains “{text}” yet.</p>;
  return (
    <div className="grid gap-10">
      {found.length > 0 && (
        <section>
          <h2 className="mb-2 text-xl">Words</h2>
          <WordList found={found} project={project} />
        </section>
      )}
      {lessons.length > 0 && (
        <section>
          <h2 className="mb-2 text-xl">Lessons</h2>
          <ul>
            {lessons.map((lesson) => (
              <LessonRow key={lesson.id} lesson={lesson} project={project} />
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

/** Where to go on, and what didn't work yet. */
function Now({ course, project }: { course: Course; project: string }) {
  const { next, lessons, cards, checks, weak } = course;
  const begun = lessons.done > 0 || checks.answered > 0 || next?.state !== "new";
  return (
    <Card className="mb-12 border-ink">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
        <div className="min-w-0">
          <p className="text-soft">{next ? (begun ? "Go on with" : "Begin with") : "The whole course"}</p>
          <p className="mt-0.5 font-display text-2xl leading-tight font-semibold">
            {next ? <Prose text={next.title} /> : "You have finished every lesson"}
          </p>
        </div>
        {next ? (
          <LinkButton look="main" href={`/projects/${project}/learn/${next.id}`}>
            {next.state === "new" ? "Open the lesson" : "Continue"}
          </LinkButton>
        ) : (
          <LinkButton look="main" href={`/projects/${project}/prepare`}>
            Prepare for the interview
          </LinkButton>
        )}
      </div>
      <div
        role="progressbar"
        aria-label="Finished lessons"
        aria-valuenow={lessons.done}
        aria-valuemax={lessons.total}
        className="mt-5 h-2 overflow-hidden rounded-full bg-sunk"
      >
        <div className="h-full rounded-full bg-good" style={{ width: `${(lessons.done / Math.max(1, lessons.total)) * 100}%` }} />
      </div>
      <p className="mt-2.5 flex flex-wrap gap-x-6 gap-y-1 text-[0.9375rem] text-soft">
        <span>
          {lessons.done} of {lessons.total} lessons finished
        </span>
        <span>
          <Link href={`/projects/${project}/cards`} className="text-link underline underline-offset-3">
            {cards.known} of {cards.total} cards known{cards.again > 0 && `, ${cards.again} to repeat`}
          </Link>
        </span>
        {checks.answered > 0 && (
          <span>
            {checks.right} of {checks.answered} questions right
          </span>
        )}
      </p>
      {weak.length > 0 && (
        <p className="mt-4 border-t border-line pt-4">
          Worth reading again:{" "}
          {weak.slice(0, 4).map((lesson, index) => (
            <span key={lesson.id}>
              {index > 0 && ", "}
              <Link href={`/projects/${project}/learn/${lesson.id}`} className="text-link underline underline-offset-3">
                <Prose text={lesson.title.split(":")[0] ?? ""} />
              </Link>{" "}
              <span className="text-soft">
                ({lesson.right} of {lesson.answered} right)
              </span>
            </span>
          ))}
        </p>
      )}
    </Card>
  );
}

export default function CoursePage() {
  const { id, overview } = useProject();
  const { data: course, error, mutate } = useApi<Course>(`/projects/${id}/course`);
  const { data: lessons } = useLessons();
  const [search, setSearch] = useState("");
  const wanted = useDeferredValue(search.trim());
  if (!course) return <Waiting error={error} retry={() => mutate()} />;
  const path = course.chapters.filter((chapter) => chapter.id !== "library");
  const library = course.chapters.find((chapter) => chapter.id === "library");
  const now = path.find((chapter) => chapter.lessons.some((lesson) => lesson.id === course.next?.id)) ?? path[0];
  const all = lessons ? words(lessons.ideas) : [];
  return (
    <>
      <PageTitle title="Your course">
        From “I know little about my own project” to “I can explain all of it”. The course was put together for this project: it teaches
        what your code really uses, with your own files as the examples.
      </PageTitle>
      {!overview.learn && <ImportAgain>a course that goes through its parts, its data and its ideas</ImportAgain>}
      <Now course={course} project={id} />
      <input
        type="search"
        aria-label="Search lessons and words"
        placeholder="Search a word, such as index or cookie"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        className={`${inputLook} mb-8 max-w-md`}
      />
      {wanted ? (
        <Found course={course} text={wanted} project={id} />
      ) : (
        <>
          <ol>
            {path.map((chapter, index) => (
              <ChapterBox key={chapter.id} chapter={chapter} number={index + 1} open={chapter === now} project={id} />
            ))}
          </ol>
          <ul className="mt-6 border-t border-line pt-6">
            {library && <ChapterBox chapter={library} open={false} project={id} />}
            {all.length > 0 && (
              <li>
                <details>
                  <summary className="inline-flex min-h-10 items-center font-medium text-link underline-offset-3 hover:underline">
                    {count(all.length, "word")} from A to Z
                  </summary>
                  <div className="mt-1 border-t border-line">
                    <WordList found={all} project={id} />
                  </div>
                </details>
              </li>
            )}
          </ul>
        </>
      )}
    </>
  );
}
