"use client";

import { useState } from "react";
import { AskMe } from "@/components/practise";
import { useProject } from "@/components/project";
import { Card, Evidence, Outside, PageTitle, Rich, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { count } from "@/lib/text";
import type { Technology } from "@/lib/types";

type Lesson = { questions: { prompt: string; points: string[] }[] };

function Questions({ name, project }: { name: string; project: string }) {
  const { data, error, mutate } = useApi<Lesson>(`/projects/${project}/lessons/${encodeURIComponent(name)}`, { revalidateOnFocus: false });
  if (!data) return <Waiting error={error} retry={() => mutate()} />;
  return (
    <ul className="grid gap-4">
      {data.questions.map((question) => (
        <li key={question.prompt}>
          <p className="font-medium">
            <Rich text={question.prompt} />
          </p>
          <ul className="mt-1 list-disc pl-5 text-soft">
            {question.points.map((point) => (
              <li key={point}>
                <Rich text={point} />
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}

function TechnologyCard({ technology, project }: { technology: Technology; project: string }) {
  const [open, setOpen] = useState(false);
  return (
    <Card id={encodeURIComponent(technology.name)}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h2 className="text-xl">{technology.name}</h2>
        <p className="text-sm text-soft">
          For {technology.purpose}, in {count(technology.files, "file")}
        </p>
      </div>
      {technology.what && (
        <p className="mt-3 max-w-3xl">
          <Rich text={technology.what} />
        </p>
      )}
      {technology.why && (
        <dl className="my-5 grid gap-5 sm:grid-cols-3">
          {(
            [
              ["Why people choose it", technology.why],
              ["What it costs", technology.cost],
              ["What else there is", technology.instead],
            ] as const
          ).map(([term, text]) => (
            <div key={term}>
              <dt className="text-sm font-medium text-soft">{term}</dt>
              <dd className="mt-1">
                <Rich text={text} />
              </dd>
            </div>
          ))}
        </dl>
      )}
      <h3 className="mb-2 font-sans text-sm font-medium tracking-normal text-soft">Where you use it</h3>
      <Evidence places={technology.evidence} project={project} most={3} />
      {technology.what && (
        <details className="mt-5" onToggle={(event) => setOpen(event.currentTarget.open)}>
          <summary className="inline-flex min-h-10 items-center font-medium text-link underline-offset-3 hover:underline">
            Interview questions, with the points of a good answer
          </summary>
          <div className="mt-3 mb-2">{open && <Questions name={technology.name} project={project} />}</div>
        </details>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-5">
        <AskMe
          project={project}
          wishes={[{ text: `Ask me about ${technology.name}`, wish: { mode: "technology", count: 3, about: technology.name } }]}
        />
        {technology.docs && <Outside href={technology.docs}>Documentation</Outside>}
      </div>
    </Card>
  );
}

export default function TechnologiesPage() {
  const { id, overview } = useProject();
  return (
    <>
      <PageTitle title="Technologies">What your project uses, why people choose it, and what they give up for it.</PageTitle>
      <div className="grid gap-5">
        {overview.technologies.map((technology) => (
          <TechnologyCard key={technology.name} technology={technology} project={id} />
        ))}
        {!overview.technologies.length && <p className="text-soft">No known framework, database or library was found in this project.</p>}
      </div>
    </>
  );
}
