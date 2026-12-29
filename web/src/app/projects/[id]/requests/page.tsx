"use client";

import { ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AskMe } from "@/components/practise";
import { useProject } from "@/components/project";
import { Trace } from "@/components/trace";
import { Address, Card, inputLook, Notice, PageTitle } from "@/components/ui";
import { count } from "@/lib/text";

function Requests() {
  const { id, overview } = useProject();
  const [search, setSearch] = useState("");
  const chosen = useSearchParams().get("route");
  const routes = overview.routes;
  const found = routes.filter((route) => `${route.method} ${route.pattern}`.toLowerCase().includes(search.toLowerCase()));
  // The most interesting one first: it changes something and goes through several functions.
  const route =
    routes.find((one) => one.id === chosen) ??
    [...routes].sort((a, b) => b.data.length + b.steps.length + b.senders.length - (a.data.length + a.steps.length + a.senders.length))[0];

  if (!route) {
    return (
      <PageTitle title="Requests">
        No requests to a server were found. This is normal for libraries, scripts and pages without a server. The{" "}
        <Link className="text-link underline" href={`/projects/${id}/code`}>
          code
        </Link>{" "}
        and its functions are still there.
      </PageTitle>
    );
  }
  return (
    <>
      <PageTitle title="Requests">
        Follow a request from the screen to the database. An interviewer will ask you to do exactly this.
      </PageTitle>
      <div className="grid gap-8 md:grid-cols-[minmax(0,17rem)_minmax(0,1fr)]">
        <div>
          <input
            type="search"
            aria-label="Search requests"
            placeholder={`Search ${count(routes.length, "request")}`}
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            className={`${inputLook} mb-3`}
          />
          <ul className="max-h-72 overflow-y-auto md:max-h-[calc(100dvh-17rem)]">
            {found.map((one) => (
              <li key={one.id}>
                <Link
                  href={`?route=${encodeURIComponent(one.id)}`}
                  scroll={false}
                  aria-current={one === route ? "true" : undefined}
                  className={`flex min-h-10 items-center gap-2 rounded-lg px-2.5 py-1 font-mono text-[0.8125rem] ${one === route ? "bg-sunk font-medium" : "hover:bg-sunk"}`}
                >
                  <span className="w-13 shrink-0 text-soft">{one.method}</span>
                  <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">
                    <Address text={one.pattern} />
                  </span>
                  {one.guards.length > 0 && <ShieldCheck className="size-4 shrink-0 text-soft" aria-label="Has checks" />}
                </Link>
              </li>
            ))}
            {!found.length && <li className="px-2.5 py-4 text-soft">No request contains “{search}”.</li>}
          </ul>
        </div>
        <Card key={route.id}>
          <h2 className="mb-5 font-mono text-lg font-semibold tracking-normal [overflow-wrap:anywhere]">
            {route.method} {route.pattern}
          </h2>
          <Trace route={route} project={id} />
          {route.gaps > 0 && (
            <Notice className="mt-6 text-sm text-soft">
              {count(route.gaps, "call")} on this way couldn't be followed with certainty and {route.gaps === 1 ? "is" : "are"} left out.
              Check in the code whether something is missing.
            </Notice>
          )}
          {route.confidence !== "exact" && (
            <Notice className="mt-3 text-sm text-soft">
              The address of this request is only likely, because it is put together while the program runs.
            </Notice>
          )}
          <div className="mt-7 border-t border-line pt-5">
            <AskMe
              project={id}
              wishes={[
                { text: "Let me explain it", wish: { mode: "open", count: 1, about: route.id } },
                { text: "Quiz me on it", wish: { mode: "quiz", count: 5, about: route.id } },
              ]}
            />
          </div>
        </Card>
      </div>
    </>
  );
}

export default function RequestsPage() {
  return (
    <Suspense>
      <Requests />
    </Suspense>
  );
}
