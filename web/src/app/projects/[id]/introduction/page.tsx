"use client";

import { useEffect, useState } from "react";
import { AskMe } from "@/components/practise";
import { useProject } from "@/components/project";
import { Button, Card, inputLook, Notice, PageTitle, Waiting } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import { list } from "@/lib/text";
import type { Decision, Overview } from "@/lib/types";

const TOPIC = "Introduction";
const PACE = 130; // spoken words per minute

function outline({ routes, models, technologies, findings }: Overview) {
  const checks = new Set(routes.flatMap((route) => route.guards));
  const main = [...routes].sort((a, b) => b.data.length + b.steps.length - a.data.length - a.steps.length)[0];
  return [
    { title: "The problem", ask: "Who uses it, and what could they not do before? One sentence, no technology.", facts: "" },
    { title: "Your part", ask: "What did you build yourself? Say “I” for your work and “we” for the work of the team.", facts: "" },
    {
      title: "How it is built",
      ask: "From the screen to the database, in one breath.",
      facts: [
        technologies.length
          ? `You use ${list(
              technologies.map((one) => one.name),
              6,
            )}.`
          : "",
        models.length
          ? `The data: ${list(
              models.map((one) => one.name),
              6,
            )}.`
          : "",
      ]
        .join(" ")
        .trim(),
    },
    {
      title: "The most interesting part",
      ask: "Choose one thing that was hard, and say how you solved it.",
      facts: main
        ? `\`${main.method} ${main.pattern}\` takes the most steps in your code${checks.size ? `, and ${checks.size === 1 ? "one check runs" : `${checks.size} different checks run`} before your requests` : ""}.`
        : "",
    },
    {
      title: "What you would do better",
      ask: "One honest weakness, and the first step to repair it.",
      facts: findings[0] ? `For example: ${findings[0].text} If that is on purpose, know why, and choose something else.` : "",
    },
  ];
}

export default function IntroductionPage() {
  const { id, overview } = useProject();
  const { data: decisions, error, mutate } = useApi<Decision[]>(`/projects/${id}/decisions`, { revalidateOnFocus: false });
  const saved = decisions?.find((one) => one.topic === TOPIC)?.reason;
  const [text, setText] = useState<string | null>(null);
  const [state, setState] = useState<"" | "saving" | "saved">("");
  const [problem, setProblem] = useState("");
  useEffect(() => {
    if (decisions) setText((now) => now ?? saved ?? "");
  }, [decisions, saved]);
  if (text === null) return <Waiting error={error} retry={() => mutate()} />;
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  const seconds = Math.round((words / PACE) * 60);

  async function save() {
    setState("saving");
    setProblem("");
    try {
      await api("PUT", `/projects/${id}/decisions`, { topic: TOPIC, reason: text });
      await mutate();
      setState("saved");
    } catch (fault) {
      setProblem(message(fault));
      setState("");
    }
  }
  return (
    <>
      <PageTitle title="Introduction">
        “Tell me about this project” comes first in almost every interview, and your answer decides what they ask next. Aim for one and a
        half to two minutes.
      </PageTitle>
      <div className="grid gap-8 lg:grid-cols-2">
        <ol className="grid content-start gap-5">
          {outline(overview).map((part, index) => (
            <li key={part.title} className="grid grid-cols-[1.75rem_1fr] gap-x-2">
              <span aria-hidden="true" className="font-display text-xl font-semibold text-soft">
                {index + 1}
              </span>
              <div>
                <h2 className="text-lg">{part.title}</h2>
                <p>{part.ask}</p>
                {part.facts && <p className="mt-1 text-soft">{part.facts.replaceAll("`", "")}</p>}
              </div>
            </li>
          ))}
        </ol>
        <Card className="self-start">
          <label htmlFor="words" className="mb-2 block font-medium">
            Your words
          </label>
          <textarea
            id="words"
            value={text}
            maxLength={2000}
            rows={13}
            onChange={(event) => {
              setText(event.target.value);
              setState("");
            }}
            placeholder="I built…"
            className={`${inputLook} resize-y leading-relaxed`}
          />
          <p className="mt-2 mb-4 text-sm text-soft" aria-live="polite">
            {words} words, about{" "}
            {seconds < 60 ? `${seconds} seconds` : `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")} minutes`} when
            spoken
            {seconds > 150 ? ". That is long. What can go?" : ""}
          </p>
          {problem && (
            <Notice tone="bad" className="mb-4">
              {problem}
            </Notice>
          )}
          <Button busy={state === "saving"} onClick={save}>
            {state === "saved" ? "Saved" : "Save"}
          </Button>
          <div className="mt-6 border-t border-line pt-5">
            <p className="mb-3 text-soft">Then close your notes and answer from memory.</p>
            <AskMe project={id} wishes={[{ text: "Introduce my project", wish: { mode: "introduction", count: 1 } }]} />
          </div>
        </Card>
      </div>
    </>
  );
}
