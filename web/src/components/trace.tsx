import { Database, Globe, Monitor, ShieldCheck, SquareFunction } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { codeLink } from "@/components/ui";
import { split } from "@/lib/text";
import type { Route } from "@/lib/types";

const ACTIONS = { read: "reads", write: "changes", delete: "deletes from", query: "queries" } as const;

function Step({
  icon: Icon,
  kind,
  name,
  place,
  depth = 0,
  last,
  children,
}: {
  icon: typeof Globe;
  kind: string;
  name: string;
  place?: { project: string; path: string; line?: number };
  depth?: number;
  last?: boolean;
  children?: ReactNode;
}) {
  return (
    <li className="relative flex gap-4 pb-6 last:pb-0" style={{ marginLeft: depth * 24 }}>
      {!last && <span aria-hidden="true" className="absolute top-9 bottom-0 left-[17px] w-0.5 bg-marker" />}
      <span className="z-[1] grid size-9 shrink-0 place-items-center rounded-full border border-line bg-card">
        <Icon className="size-4.5" aria-hidden />
      </span>
      <div className="min-w-0 pt-0.5">
        <p className="text-sm text-soft">{kind}</p>
        <p className="font-mono text-[0.9375rem] [overflow-wrap:anywhere]">{name}</p>
        {place && (
          <Link
            href={codeLink(place.project, place.path, place.line)}
            className="font-mono text-[0.8125rem] text-link underline-offset-3 hover:underline [overflow-wrap:anywhere]"
          >
            {place.path}
            {place.line ? `:${place.line}` : ""}
          </Link>
        )}
        {children}
      </div>
    </li>
  );
}

/** One request from the screen to the database. */
export function Trace({ route, project }: { route: Route; project: string }) {
  const [sender] = route.senders;
  const screen = sender?.screens[0];
  const seen = new Set<string>();
  const steps = route.steps.filter((step) => !seen.has(step.id) && seen.add(step.id));
  const last = route.data.length ? "data" : steps.length ? "steps" : route.handler ? "handler" : "route";
  return (
    <ol>
      {screen && screen !== sender?.id && (
        <Step icon={Monitor} kind="On the screen" name={split(screen).name} place={{ project, path: split(screen).path }} />
      )}
      {sender && (
        <Step
          icon={Monitor}
          kind="The browser sends the request"
          name={split(sender.id).name || split(sender.id).file}
          place={{ project, path: sender.path, line: sender.line }}
        >
          {route.senders.length > 1 && <p className="text-sm text-soft">Also sent from {route.senders.length - 1} other places</p>}
        </Step>
      )}
      <Step
        icon={Globe}
        kind="The server receives it"
        name={`${route.method} ${route.pattern}`}
        place={{ project, path: route.path, line: route.line }}
        last={last === "route"}
      />
      {route.guards.map((guard) => (
        <Step
          key={guard}
          icon={ShieldCheck}
          kind="Runs before the handler"
          name={split(guard).name}
          place={{ project, path: split(guard).path }}
        />
      ))}
      {route.handler && (
        <Step
          icon={SquareFunction}
          kind="Handles the request"
          name={split(route.handler).name}
          place={{ project, path: split(route.handler).path }}
          last={last === "handler"}
        />
      )}
      {steps.map((step, index) => (
        <Step
          key={step.id}
          icon={SquareFunction}
          kind="Uses"
          name={split(step.id).name}
          place={{ project, path: split(step.id).path }}
          depth={Math.min(step.depth, 4) - 1}
          last={last === "steps" && index === steps.length - 1}
        />
      ))}
      {route.data.map((use, index) => (
        <Step
          key={`${use.path}:${use.line}:${use.action}`}
          icon={Database}
          kind={`${split(use.by).name || "The code"} ${ACTIONS[use.action]}`}
          name={use.target}
          place={{ project, path: use.path, line: use.line }}
          last={index === route.data.length - 1}
        />
      ))}
    </ol>
  );
}
