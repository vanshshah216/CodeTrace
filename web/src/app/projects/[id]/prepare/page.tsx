"use client";

import { Check } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Prose } from "@/components/blocks";
import { useProject } from "@/components/project";
import { Button, LinkButton, PageTitle, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { count, LEVELS } from "@/lib/text";
import type { Preparation } from "@/lib/types";

export default function PreparePage() {
  const { id } = useProject();
  const { data, error, mutate } = useApi<Preparation>(`/projects/${id}/prepare`);
  const [level, setLevel] = useState(0);
  if (!data) return <Waiting error={error} retry={() => mutate()} />;
  const all = data.categories.flatMap((category) => category.questions);
  const ready = all.filter((question) => question.ready).length;
  const shown = data.categories
    .map((category) => ({ ...category, questions: category.questions.filter((question) => !level || question.level === level) }))
    .filter((category) => category.questions.length);
  const first = shown.find((category) => category.questions.some((question) => !question.ready))?.id;
  const next = all.find((question) => !question.ready);
  return (
    <>
      <PageTitle
        title="Interview preparation"
        action={
          next && (
            <LinkButton look="main" href={`/projects/${id}/prepare/${next.id}`}>
              {ready ? "Next question" : "Begin with the first"}
            </LinkButton>
          )
        }
      >
        {count(all.length, "question")} that an interviewer could ask about this project. Each one explains what they want to know, teaches
        what you need for it, and gives you an answer that you can say aloud.
      </PageTitle>
      <div className="mb-7 flex flex-wrap items-center gap-2">
        {[0, 1, 2, 3].map((one) => (
          <button
            key={one}
            type="button"
            aria-pressed={level === one}
            onClick={() => setLevel(one)}
            className={`min-h-10 rounded-lg border px-3.5 ${level === one ? "border-ink bg-marked" : "border-line bg-card hover:border-soft"}`}
          >
            {LEVELS[one] || "All levels"}
          </button>
        ))}
        <span className="ml-auto text-soft tabular-nums">
          {ready} of {all.length} ready
        </span>
      </div>
      <ul className="border-t border-line">
        {shown.map((category) => (
          <li key={`${category.id}${level}`} className="border-b border-line">
            <details open={level > 0 || category.id === first} className="group">
              <summary className="flex list-none flex-wrap items-baseline justify-between gap-x-5 py-4 [&::-webkit-details-marker]:hidden">
                <h2 className="text-xl underline-offset-4 group-hover:underline">{category.title}</h2>
                <span className="text-sm text-soft tabular-nums">
                  {category.questions.filter((question) => question.ready).length} of {category.questions.length} ready
                </span>
                <span className="w-full text-soft">{category.gist}</span>
              </summary>
              <ul className="pb-4">
                {category.questions.map((question) => (
                  <li key={question.id} className="border-t border-line">
                    <Link href={`/projects/${id}/prepare/${question.id}`} className="group/row flex items-start gap-3.5 py-3">
                      <span
                        aria-hidden="true"
                        className={`mt-1 grid size-5 shrink-0 place-items-center rounded-full border ${question.ready ? "border-good bg-good text-card" : "border-line"}`}
                      >
                        {question.ready && <Check className="size-3.5" />}
                      </span>
                      <span className="min-w-0 flex-1 font-medium text-link underline-offset-3 group-hover/row:underline">
                        <Prose text={question.prompt} />
                      </span>
                      <span className="shrink-0 text-right text-sm text-soft">
                        {LEVELS[question.level]}
                        {question.gaps > 0 && !question.ready && <span className="block">needs your words</span>}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </details>
          </li>
        ))}
      </ul>
      <div className="mt-9 flex flex-wrap items-center gap-4">
        <p className="text-soft">When you can answer them from memory:</p>
        <LinkButton href={`/projects/${id}/practice`}>Try a mock interview</LinkButton>
        <LinkButton href={`/projects/${id}/revision`}>Last-minute revision</LinkButton>
        {level > 0 && (
          <Button look="quiet" onClick={() => setLevel(0)}>
            Show all levels
          </Button>
        )}
      </div>
    </>
  );
}
