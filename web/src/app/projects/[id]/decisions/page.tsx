"use client";

import { type FormEvent, useState } from "react";
import { AskMe } from "@/components/practise";
import { useProject } from "@/components/project";
import { Button, Card, Field, inputLook, Notice, PageTitle, Waiting } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import type { Decision, Technology } from "@/lib/types";

function Entry({
  topic,
  saved,
  technology,
  project,
  done,
}: {
  topic: string;
  saved?: Decision;
  technology?: Technology;
  project: string;
  done: () => void;
}) {
  const [state, setState] = useState<"" | "saving" | "saved">("");
  const [problem, setProblem] = useState("");
  const fields = [
    ["reason", "Why did you choose it?", technology?.why, "The reason you had then, even if it was “I already knew it”."],
    ["option", "What else could you have used?", technology?.instead, "One real alternative is enough."],
    ["drawback", "What is a drawback of your choice?", technology?.cost, "Saying it yourself is stronger than being told."],
  ] as const;
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setState("saving");
    setProblem("");
    try {
      await api("PUT", `/projects/${project}/decisions`, { topic, ...Object.fromEntries(new FormData(event.currentTarget)) });
      setState("saved");
      done();
    } catch (fault) {
      setProblem(message(fault));
      setState("");
    }
  }
  return (
    <form onSubmit={save} onChange={() => setState("")} className="grid gap-5 border-t border-line p-5">
      {fields.map(([name, label, others, hint]) => (
        <Field key={name} label={label} hint={others ? `What others say: ${others}` : hint}>
          {(id, described) => (
            <textarea
              id={id}
              aria-describedby={described}
              name={name}
              rows={2}
              maxLength={2000}
              defaultValue={saved?.[name] ?? ""}
              className={`${inputLook} resize-y`}
            />
          )}
        </Field>
      ))}
      {problem && <Notice tone="bad">{problem}</Notice>}
      <Button type="submit" busy={state === "saving"} className="justify-self-start">
        {state === "saved" ? "Saved" : "Save"}
      </Button>
    </form>
  );
}

export default function DecisionsPage() {
  const { id, overview } = useProject();
  const { data: decisions, error, mutate } = useApi<Decision[]>(`/projects/${id}/decisions`, { revalidateOnFocus: false });
  const [own, setOwn] = useState<string[]>([]);
  if (!decisions) return <Waiting error={error} retry={() => mutate()} />;
  const saved = new Map(decisions.map((one) => [one.topic, one]));
  const technologies = new Map(overview.technologies.map((one) => [one.name, one]));
  const topics = [...new Set([...technologies.keys(), ...decisions.map((one) => one.topic), ...own])].filter(
    (topic) => topic !== "Introduction",
  );
  const complete = topics.filter((topic) => {
    const entry = saved.get(topic);
    return entry?.reason && entry.option && entry.drawback;
  }).length;
  return (
    <>
      <PageTitle title="Decisions">
        “Why did you use this?” No tool can read your reasons in the code, so write them down while you remember them. {complete} of{" "}
        {topics.length} are complete.
      </PageTitle>
      <ul className="grid gap-3">
        {topics.map((topic) => {
          const entry = saved.get(topic);
          const parts = [entry?.reason, entry?.option, entry?.drawback].filter(Boolean).length;
          return (
            <li key={topic}>
              <details className="rounded-box border border-line bg-card" open={own.includes(topic)}>
                <summary className="flex min-h-14 flex-wrap items-center justify-between gap-x-4 px-5 py-2">
                  <span className="font-medium">{topic}</span>
                  <span className={`text-sm ${parts === 3 ? "text-good" : "text-soft"}`}>
                    {parts === 3 ? "Complete" : parts ? `${parts} of 3 answers` : technologies.get(topic)?.purpose || "Empty"}
                  </span>
                </summary>
                <Entry topic={topic} saved={entry} technology={technologies.get(topic)} project={id} done={() => mutate()} />
              </details>
            </li>
          );
        })}
      </ul>
      <form
        className="mt-6 flex max-w-xl flex-wrap gap-2 sm:flex-nowrap"
        onSubmit={(event) => {
          event.preventDefault();
          const topic = String(new FormData(event.currentTarget).get("topic")).trim();
          if (topic) setOwn([...own, topic]);
          event.currentTarget.reset();
        }}
      >
        <input
          name="topic"
          aria-label="Another decision"
          placeholder="Another decision, such as “one table for all users”"
          maxLength={120}
          className={inputLook}
        />
        <Button type="submit" className="min-h-11 shrink-0">
          Add
        </Button>
      </form>
      <Card className="mt-10">
        <h2 className="mb-1 text-xl">Say it without your notes</h2>
        <p className="mb-4 text-soft">Interviewers ask for the reason, an alternative and a drawback. Practise all three.</p>
        <AskMe project={id} wishes={[{ text: "Ask me about my decisions", wish: { mode: "open", count: 3, skill: "decisions" } }]} />
      </Card>
    </>
  );
}
