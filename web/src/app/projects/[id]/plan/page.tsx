"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";
import { usePractise } from "@/components/practise";
import { useProject } from "@/components/project";
import { Button, Card, Field, inputLook, Notice, PageTitle, Waiting } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import { count, day, FOCUS, task, today } from "@/lib/text";
import type { Plan } from "@/lib/types";

export default function PlanPage() {
  const { id } = useProject();
  const { data: plan, error, mutate } = useApi<Plan>(`/projects/${id}/plan?today=${today()}`);
  const { busy, error: failed, start } = usePractise(id);
  const [editing, setEditing] = useState(false);
  const [problem, setProblem] = useState("");
  const [saving, setSaving] = useState(false);
  if (!plan) return <Waiting error={error} retry={() => mutate()} />;

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const given = new FormData(event.currentTarget);
    setSaving(true);
    setProblem("");
    try {
      await api("PUT", `/projects/${id}/plan`, { interview: given.get("interview"), minutes: Number(given.get("minutes")) });
      await mutate();
      setEditing(false);
    } catch (fault) {
      setProblem(message(fault));
    } finally {
      setSaving(false);
    }
  }

  const [now, ...later] = plan.days;
  return (
    <>
      <PageTitle title="Plan" action={plan.interview && !editing && <Button onClick={() => setEditing(true)}>Change date or time</Button>}>
        {plan.interview
          ? `Your interview: ${day(plan.interview)}. The plan is worked out anew each time from what you can defend and what is still open.`
          : "Tell CodeTrace when your interview is. It divides the time: first the main parts of your code, then weak points, and full mock interviews at the end."}
      </PageTitle>
      {(!plan.interview || editing) && (
        <Card className="mb-10 max-w-xl">
          <form onSubmit={save} className="grid gap-5">
            <Field label="Day of the interview">
              {(field) => (
                <input
                  id={field}
                  name="interview"
                  type="date"
                  required
                  min={today()}
                  defaultValue={plan.interview ?? ""}
                  className={`${inputLook} max-w-56`}
                />
              )}
            </Field>
            <Field label="Minutes per day" hint="Be honest. Thirty minutes that you really do are better than two hours that you skip.">
              {(field, hint) => (
                <input
                  id={field}
                  aria-describedby={hint}
                  name="minutes"
                  type="number"
                  required
                  min={10}
                  max={600}
                  step={5}
                  defaultValue={plan.minutes ?? 45}
                  className={`${inputLook} max-w-32`}
                />
              )}
            </Field>
            {problem && <Notice tone="bad">{problem}</Notice>}
            <div className="flex gap-3">
              <Button look="main" type="submit" busy={saving}>
                Make my plan
              </Button>
              {editing && <Button onClick={() => setEditing(false)}>Cancel</Button>}
            </div>
          </form>
        </Card>
      )}
      {now && (
        <Card className="mb-8 border-ink">
          <div className="mb-4 flex flex-wrap items-baseline justify-between gap-3">
            <h2 className="text-xl">
              {day(now.day)}: {FOCUS[now.focus].toLowerCase()}
            </h2>
            {!!plan.answered_today && <p className="text-sm text-soft">{count(plan.answered_today, "question")} answered so far</p>}
          </div>
          <ul className="grid gap-2">
            {now.tasks.map((one, index) => {
              const { text, mode, count: number } = task(one);
              return (
                <li
                  key={index}
                  className="flex items-center justify-between gap-3 border-t *:last:shrink-0 border-line pt-2 first:border-0 first:pt-0"
                >
                  <span>{text}</span>
                  {mode ? (
                    <Button
                      busy={busy === `${index}`}
                      disabled={!!busy}
                      onClick={() => start({ mode, count: Math.min(number, 20) }, `${index}`)}
                    >
                      Start
                    </Button>
                  ) : (
                    <Link
                      href={`/projects/${id}`}
                      className="inline-flex min-h-10 items-center px-4 text-link underline underline-offset-3"
                    >
                      Open
                    </Link>
                  )}
                </li>
              );
            })}
          </ul>
          {failed && (
            <Notice tone="warn" className="mt-4">
              {failed}
            </Notice>
          )}
        </Card>
      )}
      {later.length > 0 && (
        <ol className="grid gap-px overflow-hidden rounded-box border border-line bg-line">
          {later.map((one) => (
            <li key={one.day} className="grid gap-1 bg-card px-5 py-3 sm:grid-cols-[8rem_7rem_1fr]">
              <span className="font-medium">{day(one.day)}</span>
              <span className="text-soft">{FOCUS[one.focus]}</span>
              <span className="text-soft">
                {one.tasks
                  .map((item) => task(item).text)
                  .filter((text, index, texts) => texts.indexOf(text) === index)
                  .join(". ")}
                .
              </span>
            </li>
          ))}
        </ol>
      )}
    </>
  );
}
