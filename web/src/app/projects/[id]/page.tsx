"use client";

import Link from "next/link";
import { AiPermission } from "@/components/ai-permission";
import { Architecture } from "@/components/architecture";
import { AskMe } from "@/components/practise";
import { DeleteProject, useProject } from "@/components/project";
import { Card, Evidence, Outside, PageTitle, Rich } from "@/components/ui";
import { summarize } from "@/lib/text";

export default function OverviewPage() {
  const project = useProject();
  const { overview } = project;
  const { summary, technologies, findings, routes } = overview;
  return (
    <>
      <PageTitle title={project.name}>
        <p className="text-lg text-ink">{summarize(overview)}</p>
        {project.url && (
          <p className="mt-2 text-sm">
            <Outside href={project.url}>{project.url.replace("https://", "")}</Outside>
          </p>
        )}
      </PageTitle>

      <p className="-mt-3 mb-8">
        <Link href={`/projects/${project.id}/explained`} className="font-medium text-link underline underline-offset-3">
          Read the whole project explained, from its pages to its data
        </Link>
        <br />
        <Link href={`/projects/${project.id}/learn`} className="font-medium text-link underline underline-offset-3">
          Learn the ideas behind it, in plain words
        </Link>
      </p>

      <Card className="mb-10 border-ink">
        <h2 className="text-xl">Start here</h2>
        <p className="mt-1.5 mb-4 max-w-2xl text-soft">
          Almost every interview begins with “Tell me about this project”. Try it once now. A short quiz then shows where you stand.
        </p>
        <AskMe
          project={project.id}
          wishes={[
            { text: "Introduce my project", wish: { mode: "introduction", count: 1 } },
            { text: "Start a quiz", wish: { mode: "quiz", count: 10 } },
          ]}
        />
      </Card>

      {routes.length > 0 && (
        <section className="mb-12">
          <h2 className="mb-4 text-2xl">How the parts work together</h2>
          <Architecture overview={overview} />
          <p className="mt-3">
            <Link href={`/projects/${project.id}/requests`} className="text-link underline underline-offset-3">
              Follow a single request, step by step
            </Link>
          </p>
        </section>
      )}

      {findings.length > 0 && (
        <section className="mb-12">
          <h2 className="text-2xl">What an interviewer could notice</h2>
          <p className="mt-1.5 mb-4 max-w-2xl text-soft">
            These places invite questions. They aren't always mistakes, but you should have an answer.
          </p>
          <ul className="grid gap-3">
            {findings.map((finding) => (
              <li key={finding.text}>
                <details className="group rounded-box border border-line bg-card">
                  <summary className="flex list-none items-start gap-3 p-4 marker:hidden [&::-webkit-details-marker]:hidden">
                    <span aria-hidden="true" className="mt-0.5 font-mono text-soft transition-transform group-open:rotate-90">
                      ›
                    </span>
                    <span>
                      <Rich text={finding.text} />
                    </span>
                  </summary>
                  <div className="grid gap-3 border-t border-line p-4 sm:pl-10">
                    <p className="font-medium">
                      <Rich text={finding.ask} />
                    </p>
                    <Evidence places={finding.evidence} project={project.id} />
                  </div>
                </details>
              </li>
            ))}
          </ul>
        </section>
      )}

      {technologies.length > 0 && (
        <section className="mb-12">
          <h2 className="mb-4 text-2xl">What it is built with</h2>
          <ul className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
            {technologies.map((technology) => (
              <li key={technology.name} className="flex items-baseline justify-between gap-4 border-b border-line pb-3">
                <Link
                  href={`/projects/${project.id}/technologies#${encodeURIComponent(technology.name)}`}
                  className="font-medium text-link underline-offset-3 hover:underline"
                >
                  {technology.name}
                </Link>
                <span className="text-right text-sm text-soft">{technology.purpose}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="grid gap-6 border-t border-line pt-8">
        <AiPermission />
        <div className="flex flex-wrap items-center justify-between gap-4 text-sm text-soft">
          <p>
            Read in {overview.seconds < 1 ? "less than a second" : `${overview.seconds} seconds`}. {summary.lines.toLocaleString("en")}{" "}
            lines, of which nothing was executed.
          </p>
          <DeleteProject project={project} />
        </div>
      </section>
    </>
  );
}
