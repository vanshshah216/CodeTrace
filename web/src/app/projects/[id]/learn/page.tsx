"use client";

import Link from "next/link";
import { useDeferredValue, useMemo, useState } from "react";
import { useLessons } from "@/components/learn";
import { ImportAgain, useProject } from "@/components/project";
import { inputLook, PageTitle, Rich, Waiting } from "@/components/ui";
import { arrange, find, type Row, type Word, words } from "@/lib/learn";
import { count } from "@/lib/text";
import type { Lessons } from "@/lib/types";

function LessonRow({ row: { lesson, learned }, project }: { row: Row; project: string }) {
  return (
    <li className="border-b border-line last:border-0">
      <Link
        href={`/projects/${project}/learn/${lesson.id}`}
        className="group grid gap-x-8 gap-y-1 py-3.5 md:grid-cols-[minmax(0,1fr)_minmax(0,20rem)]"
      >
        <span>
          <span className="block text-lg font-medium text-link underline-offset-3 group-hover:underline">{lesson.title}</span>
          <span className="block text-soft">
            <Rich text={lesson.gist} />
          </span>
        </span>
        {learned && (
          <span className="block text-[0.9375rem]">
            <span className={`block text-sm font-medium ${learned.state === "found" ? "text-good" : "text-soft"}`}>
              {learned.state === "found" ? "In your project" : "Good to know next"}
            </span>
            <Rich text={learned.text[0] ?? ""} />
          </span>
        )}
      </Link>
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
              {lesson.title}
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

function Found({ lessons, text, project }: { lessons: Lessons; text: string; project: string }) {
  const found = useMemo(() => find(lessons.ideas, text), [lessons, text]);
  if (!found.words.length && !found.lessons.length) return <p className="text-soft">Nothing here explains “{text}” yet.</p>;
  return (
    <div className="grid gap-10">
      {found.words.length > 0 && (
        <section>
          <h2 className="mb-2 text-xl">Words</h2>
          <WordList found={found.words} project={project} />
        </section>
      )}
      {found.lessons.length > 0 && (
        <section>
          <h2 className="mb-1 text-xl">Lessons</h2>
          <ul>
            {found.lessons.map((lesson) => (
              <LessonRow key={lesson.id} row={{ lesson }} project={project} />
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

const summaryLook = "inline-flex min-h-10 items-center font-medium text-link underline-offset-3 hover:underline";

export default function LearnPage() {
  const { id, overview } = useProject();
  const { data, error, mutate } = useLessons();
  const [search, setSearch] = useState("");
  const wanted = useDeferredValue(search.trim());
  const arranged = useMemo(() => data && arrange(data, overview.learn?.ideas ?? []), [data, overview.learn]);
  if (!data || !arranged) return <Waiting error={error} retry={() => mutate()} />;
  const used = overview.learn?.ideas.filter((one) => one.state === "found").length ?? 0;
  const all = words(data.ideas);
  return (
    <>
      <PageTitle title="Learn">
        {used
          ? `Your project uses ${count(used, "idea")} that are explained here in plain words, each with your own code as the example.`
          : "The ideas behind websites and servers, explained in plain words."}
      </PageTitle>
      {!overview.learn && <ImportAgain>which of these ideas it uses, and where</ImportAgain>}
      <input
        type="search"
        aria-label="Search lessons and words"
        placeholder="Search a word, such as index or cookie"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        className={`${inputLook} mb-8 max-w-md`}
      />
      {wanted ? (
        <Found lessons={data} text={wanted} project={id} />
      ) : (
        <div className="grid gap-12">
          {arranged.groups.map((group) => (
            <section key={group.id}>
              <h2 className="text-2xl">{group.title}</h2>
              <p className="mt-1 mb-2 text-soft">{group.text}</p>
              <ul className="border-t border-line">
                {group.rows.map((row) => (
                  <LessonRow key={row.lesson.id} row={row} project={id} />
                ))}
              </ul>
            </section>
          ))}
          <section>
            <h2 className="mb-2 text-2xl">Everything else</h2>
            {arranged.rest.length > 0 && (
              <details open={!arranged.groups.length}>
                <summary className={summaryLook}>
                  {arranged.groups.length
                    ? `${count(arranged.rest.length, "lesson")} about ideas that weren't found in your project`
                    : "All lessons"}
                </summary>
                <ul className="mt-1 border-t border-line">
                  {arranged.rest.map((row) => (
                    <LessonRow key={row.lesson.id} row={row} project={id} />
                  ))}
                </ul>
              </details>
            )}
            <details>
              <summary className={summaryLook}>{count(all.length, "word")} from A to Z</summary>
              <div className="mt-1 border-t border-line">
                <WordList found={all} project={id} />
              </div>
            </details>
          </section>
        </div>
      )}
    </>
  );
}
