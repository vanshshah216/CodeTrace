import { area, split } from "./text.ts";
import type { Overview } from "./types.ts";

export type Box = { id: string; label: string; note: string; column: number; row: number; hidden?: string[] };
export type Link = { from: string; to: string };
export type Picture = { columns: string[]; boxes: Box[]; links: Link[]; rows: number };

const MOST = 9; // boxes in a column. The rest is counted in one box

/** Four columns, from the screen to the database. Only what the analyzer found is drawn. */
export function architecture({ routes, models }: Overview): Picture {
  const seen = [new Map<string, number>(), new Map<string, number>(), new Map<string, number>(), new Map<string, number>()] as const;
  const links = new Map<string, Link>();
  const add = (column: 0 | 1 | 2 | 3, name: string) => {
    seen[column].set(name, (seen[column].get(name) ?? 0) + 1);
    return `${column}:${name}`;
  };
  const link = (from: string, to: string) => links.set(`${from}>${to}`, { from, to });
  for (const model of models) seen[3].set(model.name, 0);

  for (const route of routes) {
    const group = add(1, `/${area(route).replace(/^\//, "")}`);
    for (const sender of route.senders) link(add(0, split(sender.screens[0] ?? sender.id).path), group);
    if (!route.handler) continue;
    const handler = add(2, split(route.handler).path);
    link(group, handler);
    for (const use of route.data) {
      const file = add(2, split(use.by).path);
      if (file !== handler) link(handler, file);
      if (seen[3].has(use.target)) link(file, add(3, use.target));
    }
  }

  const boxes: Box[] = [];
  const standsFor = new Map<string, string>();
  for (const [column, names] of seen.entries()) {
    const sorted = [...names.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const shown = sorted.length > MOST ? sorted.slice(0, MOST - 1) : sorted;
    const rest = sorted.slice(shown.length);
    for (const [row, [name]] of shown.entries()) {
      boxes.push({
        id: `${column}:${name}`,
        label: name.split("/").pop() || name,
        note: column === 1 ? "" : name.split("/").slice(0, -1).join("/"),
        column,
        row,
      });
    }
    if (rest.length) {
      const id = `${column}:…`;
      boxes.push({ id, label: `${rest.length} more`, note: "", column, row: shown.length, hidden: rest.map(([name]) => name) });
      for (const [name] of rest) standsFor.set(`${column}:${name}`, id);
    }
  }
  untangle(boxes, [...links.values()]);
  const drawn = new Map<string, Link>();
  for (const { from, to } of links.values()) {
    const link = { from: standsFor.get(from) ?? from, to: standsFor.get(to) ?? to };
    if (link.from !== link.to) drawn.set(`${link.from}>${link.to}`, link);
  }
  return {
    columns: ["Screens", "Requests", "Server code", "Data"],
    boxes,
    links: [...drawn.values()],
    rows: Math.max(1, ...boxes.map((box) => box.row + 1)),
  };
}

/** Boxes move next to what they are connected with, column by column, so that fewer lines cross. "9 more" stays at the end. */
function untangle(boxes: Box[], links: Link[]) {
  const byId = new Map(boxes.map((box) => [box.id, box]));
  for (const [column, beside] of [
    [2, 1],
    [3, 2],
    [0, 1],
  ]) {
    const height = new Map<Box, number>();
    const moving = boxes.filter((box) => box.column === column && !box.hidden);
    for (const box of moving) {
      const rows = links.flatMap(({ from, to }) => {
        const other = byId.get(from === box.id ? to : to === box.id ? from : "");
        return other && other.column === beside ? [other.row] : [];
      });
      height.set(box, rows.length ? rows.reduce((sum, row) => sum + row, 0) / rows.length : box.row + boxes.length);
    }
    moving.sort((a, b) => (height.get(a) ?? 0) - (height.get(b) ?? 0) || a.row - b.row);
    for (const [row, box] of moving.entries()) box.row = row;
  }
}

/** Everything on a way through `start`, in both directions. */
export function around(start: string, links: Link[]): Set<string> {
  const found = new Set([start]);
  for (const [here, there] of [
    ["from", "to"],
    ["to", "from"],
  ] as const) {
    const open = [start];
    const been = new Set(open);
    while (open.length) {
      const id = open.pop();
      for (const link of links) {
        if (link[here] === id && !been.has(link[there])) {
          been.add(link[there]);
          found.add(link[there]);
          open.push(link[there]);
        }
      }
    }
  }
  return found;
}
