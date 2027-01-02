"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Prose } from "@/components/blocks";
import { Question } from "@/components/check";
import { useProject } from "@/components/project";
import { Button, Card, LinkButton, Notice, PageTitle, Waiting } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import { count, LEVELS } from "@/lib/text";
import type { ChapterTest } from "@/lib/types";

export default function TestPage() {
  const { id } = useProject();
  const { chapter } = useParams<{ chapter: string }>();
  const address = `/projects/${id}/tests/${encodeURIComponent(chapter)}`;
  const { data: test, error, mutate } = useApi<ChapterTest>(address, { revalidateOnFocus: false });
  const [place, setPlace] = useState<number | null>(null); // null: the page before or after the questions
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  if (error?.status === 404)
    return (
      <PageTitle title="There is no such test">
        <div className="mt-5">
          <LinkButton href={`/projects/${id}/learn`}>Back to the course</LinkButton>
        </div>
      </PageTitle>
    );
  if (!test) return <Waiting error={error} retry={() => mutate()} />;
  const { questions, result } = test;
  const open = questions.findIndex((question) => question.answer === undefined);

  async function begin() {
    setBusy(true);
    setProblem("");
    try {
      const fresh = await api<ChapterTest>("POST", address);
      await mutate(fresh, { revalidate: false });
      setPlace(
        Math.max(
          0,
          fresh.questions.findIndex((question) => question.answer === undefined),
        ),
      );
    } catch (fault) {
      setProblem(message(fault));
    } finally {
      setBusy(false);
    }
  }
  const question = place === null ? null : questions[place];
  if (question && place !== null) {
    const answered = question.answer !== undefined;
    return (
      <div className="max-w-3xl">
        <div className="mb-8 flex items-center gap-4 text-sm text-soft">
          <h1 className="font-sans text-sm font-normal tracking-normal">Test: {test.chapter.title}</h1>
          <span className="ml-auto tabular-nums">
            {place + 1} of {questions.length}
          </span>
        </div>
        <div aria-hidden="true" className="mb-8 flex gap-1">
          {questions.map((one, index) => (
            <span
              key={one.key}
              className={`h-1.5 flex-1 rounded-full ${one.answer !== undefined ? (one.right ? "bg-good" : "bg-bad") : index === place ? "bg-marker" : "bg-line"}`}
            />
          ))}
        </div>
        <p className="mb-1 text-sm text-soft">{LEVELS[question.level]}</p>
        <Question key={question.key} check={question} project={id} chapter={chapter} answered={() => mutate()} />
        {answered && (
          <div className="mt-8 border-t border-line pt-6">
            <Button look="main" onClick={() => setPlace(open < 0 ? null : open)}>
              {open < 0 ? "See the result" : "Next question"}
            </Button>
          </div>
        )}
      </div>
    );
  }
  return (
    <div className="max-w-3xl">
      <p className="mb-2 text-sm">
        <Link href={`/projects/${id}/learn`} className="text-link underline underline-offset-3">
          Back to the course
        </Link>
      </p>
      <PageTitle
        title={
          result?.finished
            ? result.passed
              ? `Passed: ${result.right} of ${result.total} right`
              : `${result.right} of ${result.total} right, not passed yet`
            : `Test: ${test.chapter.title}`
        }
      >
        {result?.finished
          ? result.passed
            ? `You know the chapter “${test.chapter.title}”. A new test asks other questions where there are any.`
            : "You need 7 of 10. Read the lessons below again before you try once more, otherwise you only learn the answers by heart."
          : "Up to ten questions about this chapter, from easy to the level of an interview. Each answer is explained at once. You pass with 7 of 10."}
      </PageTitle>
      {test.again.length > 0 && result?.finished && (
        <Card className="mb-6">
          <h2 className="mb-2 text-xl">Read these again</h2>
          <ul>
            {test.again.map((lesson) => (
              <li key={lesson.id} className="border-b border-line py-2.5 last:border-0">
                <Link href={`/projects/${id}/learn/${lesson.id}`} className="font-medium text-link underline-offset-3 hover:underline">
                  <Prose text={lesson.title} />
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {problem && (
        <Notice tone="bad" className="mb-4">
          {problem}
        </Notice>
      )}
      <div className="flex flex-wrap gap-3">
        <Button look={result?.finished && !result.passed ? "plain" : "main"} busy={busy} onClick={begin}>
          {!result ? "Start the test" : result.finished ? "Take a new test" : `Go on, ${result.answered} of ${result.total} answered`}
        </Button>
        {result?.finished && <LinkButton href={`/projects/${id}/learn`}>Back to the course</LinkButton>}
      </div>
      {result?.finished && (
        <section className="mt-10">
          <h2 className="mb-5 text-xl">Your answers</h2>
          <ul className="grid grid-cols-1 gap-10">
            {questions.map((one) => (
              <li key={one.key}>
                <Question check={one} project={id} chapter={chapter} />
              </li>
            ))}
          </ul>
        </section>
      )}
      {!result && (
        <p className="mt-8 text-soft">
          It helps to read the {count(test.lessons.length, "lesson")} of this chapter first. You can also begin at once, to see what you
          already know.
        </p>
      )}
    </div>
  );
}
