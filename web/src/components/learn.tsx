"use client";

import Link from "next/link";
import { Rich } from "@/components/ui";
import { useApi } from "@/lib/api";
import type { Lessons } from "@/lib/types";

/** The lessons are the same for everybody and change only with a new version, so once is enough. */
export const useLessons = () =>
  useApi<Lessons>("/ideas", { revalidateOnFocus: false, revalidateIfStale: false, revalidateOnReconnect: false });

/** Titles begin with the word that people use at work: "Caching: keeping answers ready". Most links need only that word. */
export function LessonLink({ project, id, whole }: { project: string; id: string; whole?: boolean }) {
  const { data } = useLessons();
  const full = data?.ideas.find((one) => one.id === id)?.title;
  const title = whole ? full : full?.split(":")[0];
  if (!title) return null;
  return (
    <Link href={`/projects/${project}/learn/${id}`} className="text-link underline underline-offset-3">
      {title}
    </Link>
  );
}

/** The way that something takes, as boxes with arrows between them. */
export function Way({ stops }: { stops: string[] }) {
  return (
    <ol className="flex flex-wrap items-center gap-y-2">
      {stops.map((stop, index) => (
        <li key={index} className="flex items-center">
          {index > 0 && (
            <span aria-hidden="true" className="px-2 text-soft">
              →
            </span>
          )}
          <span className="rounded-lg border border-line bg-card px-3 py-1.5 font-medium">
            <Rich text={stop} />
          </span>
        </li>
      ))}
    </ol>
  );
}
