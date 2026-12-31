"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useLessons, Way } from "@/components/learn";
import { AskMe } from "@/components/practise";
import { useProject } from "@/components/project";
import { Card, Evidence, LinkButton, Outside, PageTitle, Rich, Waiting } from "@/components/ui";
import { arrange } from "@/lib/learn";
import type { Learned, Lesson } from "@/lib/types";

function InProject({ learned, project }: { learned?: Learned; project: string }) {
  return (
    <Card className={learned?.state === "found" ? "border-ink" : ""}>
      <h2 className="mb-2 text-xl">{learned?.state === "next" ? "Good to know next" : "In your project"}</h2>
      {learned ? (
        <div className="grid gap-3">
          {learned.text.map((sentence) => (
            <p key={sentence}>
              <Rich text={sentence} />
            </p>
          ))}
          <Evidence places={learned.evidence} project={project} />
        </div>
      ) : (
        <p className="text-soft">Nothing was found in your code that uses this. It can still come up in an interview.</p>
      )}
    </Card>
  );
}

function Questions({ lesson, learned, project }: { lesson: Lesson; learned?: Learned; project: string }) {
  return (
    <section>
      <h2 className="mb-1.5 text-2xl">Can you explain it?</h2>
      <p className="mb-5 max-w-2xl text-soft">Say the answer aloud first. Then open the points and compare.</p>
      <ul className="grid gap-4">
        {lesson.ask.map((question) => (
          <li key={question.prompt}>
            <p className="font-medium">
              <Rich text={question.prompt} />
            </p>
            <details>
              <summary className="inline-flex min-h-10 items-center text-link underline-offset-3 hover:underline">
                Points of a good answer
              </summary>
              <ul className="mt-1 list-disc pl-5">
                {question.points.map((point) => (
                  <li key={point}>
                    <Rich text={point} />
                  </li>
                ))}
              </ul>
            </details>
          </li>
        ))}
      </ul>
      {learned && (
        <div className="mt-5">
          <AskMe project={project} wishes={[{ text: "Ask me about this", wish: { mode: "ideas", count: 2, about: lesson.title } }]} />
        </div>
      )}
    </section>
  );
}

function Neighbours({ before, after, project }: { before?: Lesson; after?: Lesson; project: string }) {
  return (
    <nav aria-label="More lessons" className="flex flex-wrap justify-between gap-x-8 gap-y-3 border-t border-line pt-5">
      {(
        [
          [before, "Before"],
          [after, "Next"],
        ] as const
      ).map(
        ([lesson, name]) =>
          lesson && (
            <Link
              key={name}
              href={`/projects/${project}/learn/${lesson.id}`}
              className={`group block ${name === "Next" ? "ml-auto text-right" : ""}`}
            >
              <span className="block text-sm text-soft">{name}</span>
              <span className="font-medium text-link underline-offset-3 group-hover:underline">{lesson.title}</span>
            </Link>
          ),
      )}
    </nav>
  );
}

export default function LessonPage() {
  const { id, overview } = useProject();
  const { lesson: wanted } = useParams<{ lesson: string }>();
  const { data, error, mutate } = useLessons();
  if (!data) return <Waiting error={error} retry={() => mutate()} />;
  const { groups, rest } = arrange(data, overview.learn?.ideas ?? []);
  const order = [...groups.flatMap((group) => group.rows), ...rest];
  const place = order.findIndex((row) => row.lesson.id === wanted);
  const row = order[place];
  if (!row) {
    return (
      <PageTitle title="This lesson doesn't exist">
        <div className="mt-5">
          <LinkButton href={`/projects/${id}/learn`}>See all lessons</LinkButton>
        </div>
      </PageTitle>
    );
  }
  const { lesson, learned } = row;
  return (
    <article className="max-w-3xl">
      <p className="mb-2 text-sm text-soft">
        <Link href={`/projects/${id}/learn`} className="text-link underline underline-offset-3">
          Lessons
        </Link>
        {" / "}
        {data.groups.find((group) => group.id === lesson.group)?.title}
      </p>
      <PageTitle title={lesson.title}>
        <p className="text-lg text-ink">
          <Rich text={lesson.gist} />
        </p>
      </PageTitle>
      <div className="grid gap-10 *:min-w-0">
        <div className="grid gap-3">
          {lesson.text.map((text) => (
            <p key={text}>
              <Rich text={text} />
            </p>
          ))}
        </div>
        <InProject learned={learned} project={id} />
        <section>
          <h2 className="mb-4 text-2xl">How it works, step by step</h2>
          {lesson.flow && (
            <div className="mb-5">
              <Way stops={lesson.flow} />
            </div>
          )}
          <ol className="grid gap-3">
            {lesson.steps.map((step, index) => (
              <li key={step} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3">
                <span aria-hidden="true" className="grid size-7 place-items-center rounded-full bg-sunk text-sm font-medium">
                  {index + 1}
                </span>
                <p className="pt-0.5">
                  <Rich text={step} />
                </p>
              </li>
            ))}
          </ol>
          {lesson.code && (
            <figure className="mt-6">
              <figcaption className="mb-1.5 text-sm text-soft">A small example, not from your project</figcaption>
              <pre
                // biome-ignore lint/a11y/noNoninteractiveTabindex: long lines must be scrollable with the keyboard
                tabIndex={0}
                className="overflow-x-auto rounded-box border border-line bg-card p-4 text-[0.8125rem] leading-6"
              >
                <code>{lesson.code}</code>
              </pre>
            </figure>
          )}
        </section>
        <dl className="grid gap-6 sm:grid-cols-2">
          <div>
            <dt className="text-lg font-semibold">When you need it</dt>
            <dd className="mt-1">
              <Rich text={lesson.when} />
            </dd>
          </div>
          <div>
            <dt className="text-lg font-semibold">What it costs</dt>
            <dd className="mt-1">
              <Rich text={lesson.cost} />
            </dd>
          </div>
        </dl>
        <section>
          <h2 className="mb-2 text-xl">Common mistakes</h2>
          <ul className="grid list-disc gap-1.5 pl-5">
            {lesson.mistakes.map((mistake) => (
              <li key={mistake}>
                <Rich text={mistake} />
              </li>
            ))}
          </ul>
        </section>
        <section>
          <h2 className="mb-2 text-xl">Words you should know</h2>
          <dl>
            {Object.entries(lesson.words).map(([word, meaning]) => (
              <div key={word} className="grid gap-x-6 border-b border-line py-2 last:border-0 sm:grid-cols-[11rem_minmax(0,1fr)]">
                <dt className="font-medium">{word}</dt>
                <dd>
                  <Rich text={meaning} />
                </dd>
              </div>
            ))}
          </dl>
        </section>
        <Questions lesson={lesson} learned={learned} project={id} />
        <p>
          To read more: <Outside href={lesson.docs.url}>{lesson.docs.title}</Outside>
        </p>
        <Neighbours before={order[place - 1]?.lesson} after={order[place + 1]?.lesson} project={id} />
      </div>
    </article>
  );
}
