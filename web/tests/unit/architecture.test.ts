import assert from "node:assert/strict";
import { test } from "node:test";
import { architecture, around } from "../../src/lib/architecture.ts";
import type { Overview } from "../../src/lib/types.ts";

const route = (pattern: string, more: object = {}) => ({
  id: `route::GET ${pattern}`,
  pattern,
  senders: [],
  data: [],
  handler: null,
  guards: [],
  steps: [],
  ...more,
});
const draw = (routes: object[], models: string[] = [], screens: object[] = []) =>
  architecture({ routes, models: models.map((name) => ({ name })), guide: { screens } } as unknown as Overview);

test("a request is drawn from the screen to the data", () => {
  const picture = draw(
    [
      route("/api/orders", {
        handler: "server/orders.js::create",
        senders: [{ id: "client/api.js::send", screens: ["client/Cart.jsx::Cart"] }],
        data: [{ by: "server/stock.js::take", target: "Product", action: "write" }],
      }),
    ],
    ["Product", "User"],
  );
  assert.deepEqual(
    picture.links.map((link) => `${link.from} > ${link.to}`),
    [
      "0:client/Cart.jsx > 1:/orders",
      "1:/orders > 2:server/orders.js",
      "2:server/orders.js > 2:server/stock.js",
      "2:server/stock.js > 3:Product",
    ],
  );
  assert.ok(
    picture.boxes.some((box) => box.id === "3:User"),
    "a model that nothing uses is still shown",
  );
  assert.deepEqual([...around("3:Product", picture.links)].sort(), [
    "0:client/Cart.jsx",
    "1:/orders",
    "2:server/orders.js",
    "2:server/stock.js",
    "3:Product",
  ]);
});

test("what doesn't fit is counted, and no link points nowhere", () => {
  const picture = draw(Array.from({ length: 30 }, (_, index) => route(`/area${index}`, { handler: `server/file${index}.js::run` })));
  const boxes = new Set(picture.boxes.map((box) => box.id));
  assert.equal(picture.rows, 9);
  assert.ok(picture.boxes.some((box) => box.label === "22 more"));
  for (const link of picture.links) assert.ok(boxes.has(link.from) && boxes.has(link.to));
});

test("connected boxes stand next to each other", () => {
  const picture = draw(["a", "b", "c", "d"].map((name, index) => route(`/${name}`, { handler: `server/${"dcba"[index]}.js::run` })));
  const row = (id: string) => picture.boxes.find((box) => box.id === id)?.row;
  for (const { from, to } of picture.links) assert.equal(row(from), row(to));
});

test("a page that asks the database itself is connected with its tables", () => {
  const page = (name: string, reads: string[], changes: string[] = []) => ({ component: `app/${name}/page.tsx::Page`, reads, changes });
  const picture = draw(
    [],
    ["books", "events", "people"],
    [page("events", ["events"]), page("books", ["books", "unknown"], ["books"]), page("plain", [])],
  );
  assert.deepEqual(picture.links.map((link) => `${link.from} > ${link.to}`).sort(), [
    "0:app/books/page.tsx > 3:books",
    "0:app/events/page.tsx > 3:events",
  ]);
  const row = (id: string) => picture.boxes.find((box) => box.id === id)?.row;
  for (const { from, to } of picture.links) assert.equal(row(from), row(to));
  assert.equal(row("3:people"), 2);
});

test("a direct line doesn't run behind the server", () => {
  const contact = route("/contact", { handler: "server/mail.js::send", senders: [{ id: "app/contact/page.tsx::send", screens: [] }] });
  const picture = draw([contact], ["books"], [{ component: "app/books/page.tsx::Page", reads: ["books"], changes: [] }]);
  const row = (id: string) => picture.boxes.find((box) => box.id === id)?.row;
  assert.deepEqual([row("0:app/contact/page.tsx"), row("2:server/mail.js"), row("0:app/books/page.tsx"), row("3:books")], [0, 0, 1, 1]);
  assert.equal(picture.rows, 2);
});

test("an empty project is an empty picture", () => {
  assert.deepEqual(draw([]).boxes, []);
});

test("circles end", () => {
  assert.deepEqual(
    [
      ...around("a", [
        { from: "a", to: "b" },
        { from: "b", to: "a" },
      ]),
    ],
    ["a", "b"],
  );
});
