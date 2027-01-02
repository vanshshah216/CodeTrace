"use client";

import Link from "next/link";
import { useState } from "react";
import { AiPermission } from "@/components/ai-permission";
import { usePractise } from "@/components/practise";
import { useProject } from "@/components/project";
import { useMe } from "@/components/session";
import { Button, Card, LinkButton, Notice, PageTitle } from "@/components/ui";
import { useApi } from "@/lib/api";
import { count, MOCKS, MODES, SKILLS } from "@/lib/text";
import type { Mode, Progress } from "@/lib/types";

const FIRST: Mode[] = ["quiz", "open", "weak"];

export default function PracticePage() {
  const project = useProject();
  const me = useMe();
  const { busy, error, start } = usePractise(project.id);
  const { data: progress } = useApi<Progress>(`/projects/${project.id}/progress`);
  const [skill, setSkill] = useState("");
  const quiz = project.questions.quiz ?? 0;
  const due = progress ? progress.total.weak + progress.total.due : null;
  const topics = (progress?.skills ?? []).filter((one) => SKILLS[one.name] && one.name !== "introduction");
  return (
    <>
      <PageTitle title="Practice">
        {count(quiz + (project.questions.open ?? 0), "question")} about this project are ready. All of them were worked out from your code,
        and each solution shows the lines that prove it.
      </PageTitle>
      {me.ai && !project.ai_allowed && (
        <Card className="mb-6">
          <AiPermission />
        </Card>
      )}
      <Card className="mb-10 border-ink">
        <h2 className="text-2xl">Mock interview</h2>
        <p className="mt-1.5 max-w-2xl text-soft">
          One question at a time, from easy to hard, with follow-up questions. After each answer you see what was good and what was missing,
          and at the end what to prepare next.
        </p>
        <ul className="mt-4">
          {[...MOCKS, "interview" as const].map((mode) => (
            <li key={mode} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 border-t border-line py-3.5 last:pb-0">
              <div className="min-w-0 flex-1 basis-72">
                <h3 className="text-lg">{MODES[mode].name}</h3>
                <p className="text-soft">{MODES[mode].about}</p>
              </div>
              <Button
                aria-label={`Start, ${count(MODES[mode].count, "question")}: ${MODES[mode].name}`}
                busy={busy === mode}
                disabled={!!busy}
                onClick={() => start({ mode, count: MODES[mode].count }, mode)}
              >
                Start, {count(MODES[mode].count, "question")}
              </Button>
            </li>
          ))}
        </ul>
      </Card>
      <h2 className="mb-4 text-xl">Single questions</h2>
      <div className="grid gap-4 md:grid-cols-3">
        {FIRST.map((mode) => {
          const { name, about, count: number } = MODES[mode];
          const nothing = mode === "weak" && due === 0;
          return (
            <Card key={mode} className="flex flex-col">
              <h3 className="text-lg">{name}</h3>
              <p className="mt-1.5 mb-5 flex-1 text-soft">
                {nothing ? "Nothing is weak or due right now. New questions bring you further." : about}
              </p>
              <Button
                busy={busy === mode}
                disabled={!!busy || nothing}
                onClick={() => start({ mode, count: number }, mode)}
                className="self-start"
              >
                Start, {count(number, "question")}
              </Button>
            </Card>
          );
        })}
      </div>
      {error && (
        <Notice tone="warn" className="mt-4">
          {error}
        </Notice>
      )}

      <section className="mt-10">
        <h2 className="mb-1 text-xl">One topic</h2>
        <p className="mb-4 text-soft">You can also start a practice from a single request, file or technology.</p>
        <div className="flex flex-wrap gap-2">
          {topics.map((one) => (
            <button
              key={one.name}
              type="button"
              aria-pressed={skill === one.name}
              onClick={() => setSkill(skill === one.name ? "" : one.name)}
              className={`min-h-10 rounded-lg border px-3.5 ${skill === one.name ? "border-ink bg-marked" : "border-line bg-card hover:border-soft"}`}
            >
              {SKILLS[one.name]?.name} <span className="text-sm text-soft">{one.total}</span>
            </button>
          ))}
        </div>
        {skill && (
          <div className="mt-4 flex flex-wrap items-center gap-4">
            <p>{SKILLS[skill]?.about}.</p>
            <Button
              look="main"
              busy={busy === "skill"}
              disabled={!!busy}
              onClick={() => start({ mode: modeOf(skill), count: modeOf(skill) === "quiz" ? 8 : 3, skill }, "skill")}
            >
              Start with {SKILLS[skill]?.name.toLowerCase()}
            </Button>
          </div>
        )}
      </section>

      {!!progress?.practices.length && (
        <section className="mt-12">
          <h2 className="mb-3 text-xl">Earlier practices</h2>
          <ul className="divide-y divide-line border-y border-line">
            {progress.practices.map((practice) => (
              <li key={practice.id}>
                <Link
                  href={`/practice/${practice.id}`}
                  className="flex min-h-12 flex-wrap items-center justify-between gap-x-6 px-1 py-2 hover:bg-sunk"
                >
                  <span className="font-medium">{MODES[practice.mode].name}</span>
                  <span className="text-sm text-soft">
                    {practice.done < practice.questions
                      ? `${practice.done} of ${practice.questions} answered, continue`
                      : count(practice.questions, "question")}{" "}
                    ·{" "}
                    {new Date(practice.created).toLocaleDateString("en", {
                      day: "numeric",
                      month: "short",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {!me.ai && (
        <Notice className="mt-10 flex flex-wrap items-center justify-between gap-4">
          <span className="max-w-2xl">
            Written answers: you compare them with the facts yourself. With a free AI key, CodeTrace does it for you and asks follow-up
            questions.
          </span>
          <LinkButton href="/settings">Set up an AI</LinkButton>
        </Notice>
      )}
    </>
  );
}

function modeOf(skill: string): Mode {
  if (skill === "technology" || skill === "design" || skill === "ideas") return skill;
  return skill === "decisions" ? "open" : "quiz";
}
