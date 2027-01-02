"use client";

import { ArrowLeft, ArrowRight, Check } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Blocks, Prose } from "@/components/blocks";
import { Deck } from "@/components/cards";
import { Question } from "@/components/check";
import { useLessons } from "@/components/learn";
import { AskMe } from "@/components/practise";
import { useProject } from "@/components/project";
import { Tutor } from "@/components/tutor";
import { Button, LinkButton, Notice, Outside, PageTitle, Waiting } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import { count, LEVELS } from "@/lib/text";
import type { LessonPage, Standing } from "@/lib/types";

/** The three things that make up a lesson, and which of them are done. */
function Stages({ standing }: { standing: Standing }) {
  const stages = [
    ["#read", "Read", standing.read, ""],
    ["#cards", "Flashcards", standing.cards[0] === standing.cards[1], `${standing.cards[0]} of ${standing.cards[1]}`],
    ["#questions", "Questions", standing.checks[0] === standing.checks[1], `${standing.checks[0]} of ${standing.checks[1]}`],
  ] as const;
  return (
    <nav aria-label="Parts of this lesson" className="mb-9 border-y border-line">
      <ol className="flex flex-wrap gap-x-7">
        {stages.map(([place, name, done, text]) => (
          <li key={place}>
            <a href={place} className="flex min-h-11 items-center gap-2 underline-offset-3 hover:underline">
              <span
                aria-hidden="true"
                className={`grid size-5 place-items-center rounded-full border ${done ? "border-good bg-good text-card" : "border-soft/50"}`}
              >
                {done && <Check className="size-3.5" />}
              </span>
              {name}
              <span className="text-sm text-soft tabular-nums">{done ? "done" : text}</span>
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}

/** What is left, or where it goes on. Somebody who struggles is sent back to the text, and not forward. */
function Finish({ lesson, project }: { lesson: LessonPage; project: string }) {
  const { standing, after, chapter } = lesson;
  const over = !after || after.chapter !== chapter.id; // the chapter ends here
  const next =
    over && chapter.test
      ? { href: `/projects/${project}/tests/${chapter.id}`, text: "Take the chapter test" }
      : after
        ? { href: `/projects/${project}/learn/${after.id}`, text: "Next lesson" }
        : { href: `/projects/${project}/learn`, text: "Back to the course" };
  const left = [
    !standing.read && "read the text to the end",
    standing.cards[0] < standing.cards[1] && `turn ${count(standing.cards[1] - standing.cards[0], "more card")}`,
    standing.checks[0] < standing.checks[1] && `answer ${count(standing.checks[1] - standing.checks[0], "more question")}`,
  ].filter(Boolean);
  if (standing.state === "again")
    return (
      <Notice tone="warn">
        <p className="text-lg font-semibold">Read this lesson once more</p>
        <p className="mt-1">
          {standing.right} of {count(standing.answered, "answer")} about it {standing.answered === 1 ? "was" : "were"} right. That happens
          to everybody with new topics. Ask the tutor about the part that is still unclear, then try the questions again.
        </p>
        <div className="mt-4 flex flex-wrap gap-3">
          <Button look="main" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
            Back to the text
          </Button>
          <LinkButton look="quiet" href={next.href}>
            Go on anyway
          </LinkButton>
        </div>
      </Notice>
    );
  return (
    <div className="flex flex-wrap items-center justify-between gap-4 rounded-box border border-line bg-card p-5">
      <div>
        <p className="text-lg font-semibold">{standing.state === "done" ? "You have finished this lesson" : "Not finished yet"}</p>
        <p className="text-soft">{standing.state === "done" ? "The cards come back tomorrow." : `Still to do: ${left.join(", ")}.`}</p>
      </div>
      <LinkButton look={standing.state === "done" ? "main" : "plain"} href={next.href}>
        {next.text} <ArrowRight className="size-4" aria-hidden />
      </LinkButton>
    </div>
  );
}

function Lesson({ name }: { name: string }) {
  const { id, overview } = useProject();
  const {
    data: lesson,
    error,
    mutate,
  } = useApi<LessonPage>(`/projects/${id}/course/${encodeURIComponent(name)}`, { revalidateOnFocus: false, revalidateOnReconnect: false });
  const { data: general } = useLessons();
  const [problem, setProblem] = useState("");
  const there = lesson?.id === name;

  // So that the course can go on here the next time.
  useEffect(() => {
    if (there) api("PUT", `/projects/${id}/course/${encodeURIComponent(name)}`, { done: false }).catch(() => {});
  }, [there, id, name]);

  if (error?.status === 404)
    return (
      <PageTitle title="This lesson doesn't exist">
        <div className="mt-5">
          <LinkButton href={`/projects/${id}/learn`}>See all lessons</LinkButton>
        </div>
      </PageTitle>
    );
  if (!lesson) return <Waiting error={error} retry={() => mutate()} />;

  async function read() {
    setProblem("");
    try {
      const standing = await api<Standing>("PUT", `/projects/${id}/course/${encodeURIComponent(name)}`, { done: true });
      await mutate((old) => old && { ...old, standing }, { revalidate: false });
    } catch (fault) {
      setProblem(message(fault));
    }
  }
  const refresh = () => mutate();
  const { standing, chapter } = lesson;
  const place = chapter.lessons.indexOf(lesson.id);
  const idea = general?.ideas.find((one) => one.id === lesson.id);
  const asked = overview.learn?.ideas.some((one) => one.id === lesson.id);
  return (
    <div className="grid grid-cols-1 gap-x-12 xl:grid-cols-[minmax(0,1fr)_21.5rem]">
      <article className="mx-auto w-full max-w-[44rem] min-w-0 pb-16 xl:pb-0">
        <p className="mb-2 text-sm text-soft">
          <Link href={`/projects/${id}/learn`} className="text-link underline underline-offset-3">
            {chapter.title}
          </Link>
          , lesson {place + 1} of {chapter.lessons.length}, about {lesson.minutes} minutes
        </p>
        <PageTitle title={lesson.title.replaceAll("`", "")}>
          <p className="text-lg text-ink">
            <Prose text={lesson.gist} />
          </p>
        </PageTitle>
        <Stages standing={standing} />

        <div id="read">
          <Blocks blocks={lesson.blocks} project={id} refresh={refresh} />
        </div>

        <section id="cards" className="mt-14 border-t border-line pt-9">
          <h2 className="text-2xl">Flashcards</h2>
          {standing.read ? (
            <>
              <p className="mt-1.5 mb-5 text-soft">
                The most important points of this lesson. Be honest: a card that you didn't know comes back sooner.
              </p>
              <Deck cards={lesson.cards} project={id} turned={refresh} />
            </>
          ) : (
            <>
              <p className="mt-1.5 mb-4 text-soft">
                {count(lesson.cards.length, "card")} about what you have just read. They show what stayed in your memory, and what didn't.
              </p>
              <Button look="main" onClick={read}>
                I've read the lesson, show me the cards
              </Button>
              {problem && (
                <Notice tone="bad" className="mt-3">
                  {problem}
                </Notice>
              )}
            </>
          )}
        </section>

        <section id="questions" className="mt-14 border-t border-line pt-9">
          <h2 className="text-2xl">Check your understanding</h2>
          <p className="mt-1.5 mb-7 text-soft">Every answer is explained, the wrong ones too.</p>
          <ol className="grid grid-cols-1 gap-10">
            {lesson.checks.map((check) => (
              <li key={check.key}>
                <p className="mb-1 text-sm text-soft">{LEVELS[check.level]}</p>
                <Question check={check} project={id} answered={refresh} />
              </li>
            ))}
          </ol>
        </section>

        {asked && (
          <section className="mt-12">
            <h2 className="mb-1.5 text-xl">Can you explain it yourself?</h2>
            <p className="mb-4 text-soft">Answer in writing, as you would in an interview. You see afterwards which points were missing.</p>
            <AskMe
              project={id}
              wishes={[{ text: "Ask me about this", wish: { mode: "ideas", count: 2, about: idea?.title ?? lesson.title } }]}
            />
          </section>
        )}

        <div className="mt-12">
          <Finish lesson={lesson} project={id} />
        </div>
        <nav aria-label="More lessons" className="mt-8 flex flex-wrap justify-between gap-x-8 gap-y-4">
          {lesson.before && (
            <Link href={`/projects/${id}/learn/${lesson.before.id}`} className="group inline-flex items-center gap-2">
              <ArrowLeft className="size-4 text-soft" aria-hidden />
              <span className="text-link underline-offset-3 group-hover:underline">
                <Prose text={lesson.before.title} />
              </span>
            </Link>
          )}
          {lesson.after && (
            <Link href={`/projects/${id}/learn/${lesson.after.id}`} className="group ml-auto inline-flex items-center gap-2 text-right">
              <span className="text-link underline-offset-3 group-hover:underline">
                <Prose text={lesson.after.title} />
              </span>
              <ArrowRight className="size-4 text-soft" aria-hidden />
            </Link>
          )}
        </nav>
        {idea && (
          <p className="mt-8 text-sm text-soft">
            To read more: <Outside href={idea.docs.url}>{idea.docs.title}</Outside>
          </p>
        )}
      </article>
      <Tutor lesson={lesson} project={id} />
    </div>
  );
}

export default function LessonRoom() {
  const { lesson } = useParams<{ lesson: string }>();
  return <Lesson key={lesson} name={lesson} />;
}
