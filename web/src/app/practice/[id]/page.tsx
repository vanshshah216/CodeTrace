"use client";

import { ArrowLeft, ArrowRight, ChevronDown } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useEffectEvent, useState } from "react";
import { verdictOf } from "@/components/feedback";
import { usePractise } from "@/components/practise";
import { Quiz } from "@/components/quiz";
import { Summary } from "@/components/summary";
import { Button, LinkButton, Notice, PageTitle, Rich, Waiting } from "@/components/ui";
import { Written } from "@/components/written";
import { api, useApi } from "@/lib/api";
import { isInterview, MODES, skill } from "@/lib/text";
import type { Answer, Practice } from "@/lib/types";

const over = (answer: Answer) => ["done", "self", "failed"].includes(answer.state);

function Clock() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const start = Date.now();
    const timer = setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => clearInterval(timer);
  }, []);
  return (
    <span className="text-sm text-soft tabular-nums" role="timer" aria-label="Time for this question">
      {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}
    </span>
  );
}

export default function PracticeRoom() {
  const { id } = useParams<{ id: string }>();
  const {
    data: practice,
    error,
    mutate,
  } = useApi<Practice>(`/practices/${id}`, {
    refreshInterval: (found) => (found?.answers.some((one) => one.state === "grading" || one.better?.waiting) ? 1000 : 0),
    revalidateOnFocus: false,
  });
  const [place, setPlace] = useState<string | "end" | null>(null);
  const interview = practice?.mode === "interview";
  const answers = practice?.answers ?? [];
  const open = answers.find((one) => !over(one));
  const current = answers.find((one) => one.id === place) ?? null;

  // Begin with the first open question.
  useEffect(() => {
    if (practice && place === null) setPlace(open?.id ?? "end");
  }, [practice, place, open]);

  // In an interview the next question comes at once, and all feedback at the end.
  const goOn = useEffectEvent(async (id: string) => {
    const answer = answers.find((one) => one.id === id);
    if (answer?.state === "done" && answer.score === 1 && ["request", "page"].includes(answer.kind)) {
      await api("POST", `/answers/${answer.id}/harder`).catch(() => {}); // it has none, or it was already asked
      await mutate();
    }
    next();
  });
  const finished = interview && current && over(current) ? current.id : "";
  useEffect(() => {
    if (finished) goOn(finished);
  }, [finished]);

  function next() {
    const from = answers.findIndex((one) => one.id === place);
    const following = answers.slice(from + 1).find((one) => !over(one)) ?? answers.find((one) => !over(one) && one.id !== place);
    setPlace(following?.id ?? "end");
    window.scrollTo({ top: 0 });
  }

  if (!practice || place === null) {
    return (
      <main id="main" className="mx-auto max-w-3xl px-5 py-16">
        <Waiting error={error} retry={() => mutate()} />
        {error?.status === 404 && (
          <div className="mt-5">
            <LinkButton href="/projects">Go to your projects</LinkButton>
          </div>
        )}
      </main>
    );
  }
  const { project } = practice;
  const at = answers.findIndex((one) => one.id === place);
  const refresh = () => mutate();
  return (
    <>
      <header className="sticky top-0 z-10 border-b border-line bg-page/95 backdrop-blur-sm">
        <div className="mx-auto flex min-h-14 max-w-3xl items-center gap-4 px-5">
          <Link
            href={`/projects/${project.id}/practice`}
            className="-ml-2 inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-soft hover:text-ink"
          >
            <ArrowLeft className="size-4" aria-hidden /> <span className="max-w-32 truncate sm:max-w-60">{project.name}</span>
          </Link>
          <span className="ml-auto font-medium">{MODES[practice.mode].name}</span>
          {current && (
            <span className="text-soft tabular-nums">
              {at + 1} of {answers.length}
            </span>
          )}
          {interview && current && <Clock key={current.id} />}
        </div>
        <div className="mx-auto flex max-w-3xl gap-1 px-5" aria-hidden="true">
          {answers.map((one) => (
            <span
              key={one.id}
              className={`h-1 flex-1 ${one.id === place ? "bg-marker" : !over(one) ? "bg-line" : interview && place !== "end" ? "bg-soft" : one.right ? "bg-good" : one.right === false ? "bg-bad" : "bg-soft"}`}
            />
          ))}
        </div>
      </header>
      <main id="main" className="mx-auto max-w-3xl px-5 py-10">
        {current ? (
          <>
            {!interview && (
              <p className="mb-2 text-sm text-soft">
                {skill(current.skill)}, {["easy", "medium", "hard"][current.level - 1] ?? "medium"}
              </p>
            )}
            {current.form === "quiz" ? (
              <Quiz key={current.id} answer={current} project={project.id} refresh={refresh} />
            ) : (
              <Written key={current.id} answer={current} project={project.id} ai={project.ai_allowed} quiet={interview} refresh={refresh} />
            )}
            {!interview && current.state === "done" && (
              <NextStep
                answer={current}
                last={!answers.some((one) => !over(one) && one.id !== current.id)}
                next={next}
                harder={async () => {
                  const { added } = await api<{ added: boolean }>("POST", `/answers/${current.id}/harder`);
                  const fresh = await mutate();
                  const after = fresh?.answers[at + 1];
                  if (added && after) setPlace(after.id);
                  else next();
                }}
              />
            )}
          </>
        ) : (
          <End practice={practice} refresh={refresh} />
        )}
      </main>
    </>
  );
}

function NextStep({ answer, last, next, harder }: { answer: Answer; last: boolean; next: () => void; harder: () => Promise<void> }) {
  const onKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.key === "Enter" && !(event.target as HTMLElement).closest("input, textarea, a, button, dialog, select")) next();
  });
  useEffect(() => {
    // Not at once: the same key press has just checked the answer.
    const timer = setTimeout(() => window.addEventListener("keyup", onKey), 400);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("keyup", onKey);
    };
  }, []);
  return (
    <div className="mt-8 flex flex-wrap gap-3 border-t border-line pt-6">
      <Button look="main" onClick={next}>
        {last ? "Finish" : "Next question"} <ArrowRight className="size-4" aria-hidden />
      </Button>
      {["request", "page"].includes(answer.kind) && answer.form === "open" && answer.score === 1 && (
        <Button onClick={harder}>Ask me something harder</Button>
      )}
    </div>
  );
}

function title({ answers, mode }: Practice, right: number, counted: number): string {
  if (!counted) return isInterview(mode) ? "The interview is over" : "That's all for now";
  return answers.every((one) => one.form === "quiz") ? `${right} of ${counted} right` : `${right} of ${counted} hold in an interview`;
}

function End({ practice, refresh }: { practice: Practice; refresh: () => Promise<unknown> }) {
  const { answers, project, mode } = practice;
  const { busy, error, start } = usePractise(project.id);
  const counted = answers.filter((one) => one.right !== null);
  const right = counted.filter((one) => one.right).length;
  const unmarked = answers.filter((one) => one.state === "self" || one.state === "failed").length;
  const topics = [...new Set(counted.filter((one) => !one.right).map((one) => skill(one.skill).toLowerCase()))];
  return (
    <>
      <PageTitle title={title(practice, right, counted.length)}>
        {unmarked > 0
          ? `${unmarked === 1 ? "One answer is" : `${unmarked} answers are`} not marked yet. Open ${unmarked === 1 ? "it" : "them"} below and compare what you said with the facts.`
          : topics.length
            ? `Look again at: ${topics.join(", ")}. These questions come back in “Weak and due”.`
            : "Everything was right. These questions come back later, so that it stays that way."}
      </PageTitle>
      {isInterview(mode) && <Summary practice={practice.id} project={project.id} marked={counted.length} />}
      <ul className="grid gap-3">
        {answers.map((answer, index) => {
          const verdict = verdictOf(answer);
          return (
            <li key={answer.id}>
              <details
                className="group rounded-box border border-line bg-card"
                open={answer.state === "self" && index === answers.findIndex((one) => one.state === "self")}
              >
                <summary className="flex list-none items-start gap-4 p-4 sm:p-5 [&::-webkit-details-marker]:hidden">
                  <span className="min-w-0 flex-1">
                    <span className="block">
                      <Rich text={answer.prompt} />
                    </span>
                    <span className={`text-sm ${verdict.tone}`}>
                      {answer.form === "quiz"
                        ? answer.right
                          ? "Right"
                          : answer.right === false
                            ? "Not right"
                            : "Not counted"
                        : verdict.text}
                    </span>
                  </span>
                  <ChevronDown className="mt-1 size-4 shrink-0 text-soft transition-transform group-open:rotate-180" aria-hidden />
                </summary>
                <div className="border-t border-line p-4 sm:p-6 [&_h1]:sr-only">
                  {answer.form === "quiz" ? (
                    <Quiz answer={answer} project={project.id} refresh={refresh} />
                  ) : (
                    <Written answer={answer} project={project.id} ai={project.ai_allowed} refresh={refresh} />
                  )}
                </div>
              </details>
            </li>
          );
        })}
      </ul>
      {error && (
        <Notice tone="warn" className="mt-5">
          {error}
        </Notice>
      )}
      <div className="mt-8 flex flex-wrap gap-3">
        <Button look="main" busy={!!busy} onClick={() => start({ mode, count: Math.min(20, MODES[mode].count) })}>
          Practise again
        </Button>
        <LinkButton href={`/projects/${project.id}/progress`}>See my progress</LinkButton>
      </div>
    </>
  );
}
