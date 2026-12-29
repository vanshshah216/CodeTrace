"use client";

import { FileArchive, GitBranch, LoaderCircle, Plus, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { ImportForm } from "@/components/import-form";
import { TopBar } from "@/components/session";
import { Card, LinkButton, PageTitle, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { count, language, list, WORKING } from "@/lib/text";
import type { ProjectHead } from "@/lib/types";

export default function Projects() {
  const {
    data: projects,
    error,
    mutate,
  } = useApi<ProjectHead[]>("/projects", {
    refreshInterval: (found) => (found?.some((p) => !["ready", "failed"].includes(p.state)) ? 1500 : 0),
  });
  return (
    <>
      <TopBar />
      <main id="main" className="mx-auto max-w-5xl px-5 py-10">
        {!projects ? (
          <Waiting error={error} retry={() => mutate()} />
        ) : projects.length === 0 ? (
          <div className="mx-auto max-w-xl">
            <PageTitle title="Import your first project">
              Choose the project that you want to talk about in your interview. CodeTrace reads it without running it, and works out
              questions about it.
            </PageTitle>
            <Card>
              <ImportForm />
            </Card>
          </div>
        ) : (
          <>
            <PageTitle
              title="Your projects"
              action={
                <LinkButton href="/projects/new" look="main">
                  <Plus className="size-4" aria-hidden /> Import a project
                </LinkButton>
              }
            />
            <ul className="grid gap-3">
              {projects.map((project) => (
                <li key={project.id}>
                  <Link
                    href={`/projects/${project.id}`}
                    className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-box border border-line bg-card p-5 transition-colors hover:border-soft"
                  >
                    {project.source === "github" ? (
                      <GitBranch className="size-5 text-soft" aria-label="From GitHub" />
                    ) : (
                      <FileArchive className="size-5 text-soft" aria-label="From a ZIP file" />
                    )}
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-display text-lg font-semibold">{project.name}</span>
                      <span className="text-sm text-soft">
                        {project.summary
                          ? `${count(project.summary.files, "file")}, ${count(project.summary.routes, "route")}, ${list(Object.keys(project.summary.languages).map(language))}`
                          : project.error || WORKING[project.state]}
                      </span>
                    </span>
                    {project.state === "failed" ? (
                      <TriangleAlert className="size-5 text-bad" aria-label="Import failed" />
                    ) : project.state !== "ready" ? (
                      <LoaderCircle className="size-5 animate-spin text-soft" aria-label="Working" />
                    ) : null}
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}
      </main>
    </>
  );
}
