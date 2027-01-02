import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import {
  area,
  count,
  day,
  isInterview,
  LONGEST_ANSWER,
  list,
  MOCKS,
  MODES,
  marks,
  pieces,
  short,
  split,
  spoken,
  summarize,
  task,
  today,
} from "../../src/lib/text.ts";
import type { Overview, Route } from "../../src/lib/types.ts";

test("names are taken apart", () => {
  assert.deepEqual(split("backend/orders.js::Orders.create"), { path: "backend/orders.js", name: "Orders.create", file: "orders.js" });
  assert.deepEqual(split("index.js"), { path: "index.js", name: "", file: "index.js" });
});

test("a file with a common name is shown with its folder", () => {
  assert.equal(short("lib/dataStore.ts"), "dataStore.ts");
  assert.equal(short("app/faculty/[id]/page.tsx"), "faculty/[id]/page.tsx");
  assert.equal(short("app/(shop)/page.tsx"), "app/(shop)/page.tsx");
  assert.equal(short("server/index.js"), "server/index.js");
  assert.equal(short("index.js"), "index.js");
});

test("an answer that can be typed is never too long for the server", () => {
  const source = readFileSync(new URL("../../../analyzer/src/codetrace/grade.py", import.meta.url), "utf-8");
  assert.equal(Number(/^MAX_ANSWER = ([\d_]+)/m.exec(source)?.[1]?.replaceAll("_", "")), LONGEST_ANSWER);
});

test("numbers and lists read like sentences", () => {
  assert.equal(count(1, "file"), "1 file");
  assert.equal(count(1200, "query", "queries"), "1,200 queries");
  assert.equal(list([]), "");
  assert.equal(list(["A"]), "A");
  assert.equal(list(["A", "B", "C"]), "A, B and C");
  assert.equal(list(["A", "B", "C", "D", "E", "F"]), "A, B, C and 3 more");
});

test("a day is counted from the user's own midnight", () => {
  const late = new Date(2026, 11, 31, 23, 50);
  assert.equal(today(late), "2026-12-31");
  assert.equal(day("2026-12-31", late), "Today");
  assert.equal(day("2027-01-01", late), "Tomorrow");
  assert.equal(day("2027-01-04", late), "Mon, Jan 4");
  assert.equal(today(new Date(2026, 0, 5, 0, 10)), "2026-01-05");
});

test("a day stays right when the clocks change", () => {
  for (let month = 0; month < 12; month++) {
    for (let date = 1; date <= 28; date++) {
      assert.equal(day(today(new Date(2026, month, date + 1)), new Date(2026, month, date, 0, 1)), "Tomorrow");
    }
  }
});

test("routes are grouped by what they are about", () => {
  const of = (pattern: string) => area({ pattern } as Route);
  assert.equal(of("/api/v1/orders/:id"), "orders");
  assert.equal(of("/:id"), "/");
  assert.equal(of("/users/<int:id>"), "users");
  assert.equal(of("/{proxy+}"), "/");
});

test("code in a text is recognized", () => {
  assert.deepEqual(pieces("`protect` runs before `create`."), [
    { code: true, text: "protect" },
    { code: false, text: " runs before " },
    { code: true, text: "create" },
    { code: false, text: "." },
  ]);
  assert.deepEqual(pieces(""), []);
});

test("the summary only says what was counted", () => {
  const overview = {
    summary: { files: 1, functions: 2, languages: { python: 1 }, frameworks: [] },
    routes: [],
    models: [],
  } as unknown as Overview;
  assert.equal(summarize(overview), "This project is written in Python: 1 file with 2 functions.");
  const route = { guards: ["auth.js::protect"] } as unknown as Route;
  const shop = {
    summary: { files: 3, functions: 9, languages: { javascript: 3, tsx: 1, typescript: 1 }, frameworks: ["express"] },
    routes: [route, { guards: [] }],
    models: [{ name: "Order" }],
  };
  assert.equal(
    summarize(shop as unknown as Overview),
    "This project is written in JavaScript and TypeScript: 3 files with 9 functions. Its server answers 2 requests in Express, and checks run before 1 of them. It keeps its data in Order.",
  );
  const site = { ...overview, guide: { screens: [{}, {}] } } as unknown as Overview;
  assert.equal(summarize(site), "This project is written in Python: 1 file with 2 functions. Visitors can open 2 pages.");
});

test("every task of the plan has a text, and all but reading can be started", () => {
  for (const kind of ["read", "introduction", "weak", "quiz", "open", "interview"] as const) {
    const { text, mode } = task({ kind, count: 3 } as never);
    assert.ok(text);
    assert.equal(mode === undefined, kind === "read");
  }
});

test("bold, italic and code in the texts of the course", () => {
  const plain = (text: string) => ({ kind: "plain", text });
  assert.deepEqual(marks("A **very** small *idea* in `a * b`."), [
    plain("A "),
    { kind: "bold", inside: [plain("very")] },
    plain(" small "),
    { kind: "italic", text: "idea" },
    plain(" in "),
    { kind: "code", text: "a * b" },
    plain("."),
  ]);
  assert.deepEqual(marks("**Use `next()` here**"), [
    { kind: "bold", inside: [plain("Use "), { kind: "code", text: "next()" }, plain(" here")] },
  ]);
  assert.deepEqual(marks('They ask: "And `a["b"]`?" Then *"no"*.'), [
    plain("They ask: “And "),
    { kind: "code", text: 'a["b"]' },
    plain("?” Then "),
    { kind: "italic", text: "“no”" },
    plain("."),
  ]);
  // A star alone means nothing.
  for (const text of ["2 * 3 * 4", "5* hotel", "**", "a ** b", "`x", "", "* point"])
    assert.deepEqual(marks(text), text ? [plain(text)] : []);
});

test("every kind of practice has a name, and the interviews a summary", () => {
  for (const mode of MOCKS) assert.ok(MODES[mode].name && isInterview(mode));
  assert.equal(isInterview("quiz"), false);
  assert.equal(spoken(95), "1:35 minutes");
  assert.equal(spoken(20), "20 seconds");
});
