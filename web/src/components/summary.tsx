"use client";

import Link from "next/link";
import { Prose } from "@/components/blocks";
import { Loading } from "@/components/ui";
import { useApi } from "@/lib/api";
import { LEVELS, skill } from "@/lib/text";
import type { InterviewSummary, Lost } from "@/lib/types";

/** Each point stands under its question, because "`save` calls it" means nothing alone. */
function Points({ title, all }: { title: string; all: Lost[] }) {
  if (!all.length) return null;
  return (
    <div>
      <h2 className="mb-1.5 text-lg">{title}</h2>
      <ul className="grid grid-cols-1 gap-3">
        {all.map(({ prompt, facts, more }) => (
          <li key={prompt}>
            <p className="font-medium">
              <Prose text={prompt} />
            </p>
            <ul className="mt-1 grid list-disc grid-cols-1 gap-0.5 pl-5">
              {facts.map((fact) => (
                <li key={fact}>
                  <Prose text={fact} />
                </li>
              ))}
              {more > 0 && <li className="text-soft">and {more} more, shown with your answer below</li>}
            </ul>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** What the whole interview showed: what held, what was missing, and which lessons help with it. */
export function Summary({ practice, project, marked }: { practice: string; project: string; marked: number }) {
  // With each answer that is marked, the summary changes, so the number is part of the address in the cache.
  const { data, error } = useApi<InterviewSummary>(`/practices/${practice}/summary?marked=${marked}`, { keepPreviousData: true });
  if (error) return null; // the answers below say everything too
  if (!data) return <Loading text="Putting the result together" />;
  if (!data.counted) return null;
  return (
    <section aria-label="Result" className="mb-10 rounded-box border border-ink bg-card p-5 sm:p-6">
      <p className="font-display text-2xl font-semibold">{Math.round((data.score ?? 0) * 100)}% of the points</p>
      {data.level > 0 && <p className="mt-1 text-soft">Your hardest answer that held: {LEVELS[data.level]?.toLowerCase()} level.</p>}
      <dl className="mt-4 flex flex-wrap gap-x-7 gap-y-1 border-t border-line pt-4">
        {data.skills.map((one) => (
          <div key={one.skill} className="flex gap-2">
            <dt className="text-soft">{skill(one.skill)}</dt>
            <dd className="tabular-nums">
              {one.right} of {one.asked}
            </dd>
          </div>
        ))}
      </dl>
      <div className="mt-5 grid gap-6">
        <div>
          <h2 className="mb-1.5 text-lg">What held</h2>
          {data.strong.length ? (
            <ul className="grid list-disc grid-cols-1 gap-1 pl-5">
              {data.strong.map((one) => (
                <li key={one.prompt}>
                  <Prose text={one.prompt} />
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-soft">Nothing held completely yet. The first interview is the hardest.</p>
          )}
        </div>
        <Points title="What you left out" all={data.missing} />
        <Points title="What was wrong" all={data.wrong} />
        {data.prepare.length > 0 && (
          <div>
            <h2 className="mb-1.5 text-lg">Prepare this next</h2>
            <ul className="grid grid-cols-1 gap-1.5">
              {data.prepare.map((lesson) => (
                <li key={lesson.id}>
                  <Link href={`/projects/${project}/learn/${lesson.id}`} className="font-medium text-link underline underline-offset-3">
                    <Prose text={lesson.title} />
                  </Link>{" "}
                  <span className="text-soft">
                    helps with {lesson.questions.length === 1 ? "one answer" : `${lesson.questions.length} answers`}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
