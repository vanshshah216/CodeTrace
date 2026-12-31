"use client";

import { useState } from "react";
import { architecture, around, type Box } from "@/lib/architecture";
import type { Overview } from "@/lib/types";

const WIDTH = 200;
const GAP = 72;
const ROW = 58;
const HEIGHT = 44;
const TOP = 34;
const TOTAL = 4 * WIDTH + 3 * GAP;
const part = (x: number) => `${(x / TOTAL) * 100}%`; // the picture grows and shrinks with the page

const left = (box: Box) => box.column * (WIDTH + GAP);
const middle = (box: Box) => TOP + box.row * ROW + HEIGHT / 2;

/** The parts of the project and how they are connected. Pointing at a part shows everything that belongs to it. */
export function Architecture({ overview }: { overview: Overview }) {
  const [chosen, setChosen] = useState<string | null>(null);
  const [fixed, setFixed] = useState<string | null>(null);
  const picture = architecture(overview);
  const active = chosen ?? fixed;
  const bright = active ? around(active, picture.links) : null;
  const byId = new Map(picture.boxes.map((box) => [box.id, box]));
  const height = TOP + picture.rows * ROW;
  return (
    <figure>
      <div className="overflow-x-auto pb-2">
        <div className="relative min-w-[46rem]" style={{ maxWidth: TOTAL, height }}>
          <svg viewBox={`0 0 ${TOTAL} ${height}`} preserveAspectRatio="none" className="absolute inset-0 size-full" aria-hidden="true">
            {picture.links.map(({ from, to }) => {
              const [a, b] = [byId.get(from), byId.get(to)];
              if (!a || !b) return null;
              const on = bright?.has(from) && bright.has(to);
              const [x1, y1, x2, y2] = [left(a) + WIDTH, middle(a), left(b), middle(b)];
              // Two files of the server stand in the same column, so their line goes around the outside.
              const path =
                a.column === b.column
                  ? `M${x1} ${y1} C${x1 + 36} ${y1}, ${x1 + 36} ${y2}, ${x1} ${y2}`
                  : `M${x1} ${y1} C${x1 + GAP / 2} ${y1}, ${x2 - GAP / 2} ${y2}, ${x2} ${y2}`;
              return (
                <path
                  key={`${from}>${to}`}
                  d={path}
                  fill="none"
                  stroke={on ? "var(--marker)" : "var(--soft)"}
                  vectorEffect="non-scaling-stroke"
                  strokeWidth={on ? 3 : 1.25}
                  opacity={on ? 1 : bright ? 0.12 : 0.45}
                />
              );
            })}
          </svg>
          {picture.columns.map(
            (name, column) =>
              picture.boxes.some((box) => box.column === column) && (
                <p key={name} className="absolute top-0 text-sm font-medium text-soft" style={{ left: part(column * (WIDTH + GAP)) }}>
                  {name}
                </p>
              ),
          )}
          {picture.boxes.map((box) => (
            <button
              key={box.id}
              type="button"
              aria-pressed={fixed === box.id}
              title={box.hidden?.join("\n") ?? (box.note ? `${box.note}/${box.label}` : box.label)}
              onClick={() => setFixed(fixed === box.id ? null : box.id)}
              onMouseEnter={() => setChosen(box.id)}
              onMouseLeave={() => setChosen(null)}
              onFocus={() => setChosen(box.id)}
              onBlur={() => setChosen(null)}
              className={`absolute flex flex-col justify-center rounded-lg border px-3 text-left transition-opacity ${
                active === box.id ? "border-ink bg-marked" : "border-line bg-card"
              } ${bright && !bright.has(box.id) ? "opacity-30" : ""}`}
              style={{ left: part(left(box)), top: TOP + box.row * ROW, width: part(WIDTH), height: HEIGHT }}
            >
              <span className="block w-full truncate font-mono text-[0.8125rem] leading-tight">{box.label}</span>
              {box.note && <span className="block w-full truncate text-xs leading-tight text-soft">{box.note}</span>}
            </button>
          ))}
        </div>
      </div>
      <figcaption className="mt-2 text-sm text-soft">Point at a part to see what it is connected to. Click to keep it marked.</figcaption>
    </figure>
  );
}
