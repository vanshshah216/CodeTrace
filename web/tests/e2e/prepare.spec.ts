import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { expect, type Page, test } from "@playwright/test";
import { listen, look, problems } from "./look.ts";
import { zip } from "./zip.ts";

/** What comes after the first practice: interview, progress, plan and preparation. Has its own account, so it runs beside the journey. */
test.describe.configure({ mode: "serial" });

const PASSWORD = randomBytes(12).toString("base64url");
const bundle = process.env.PROJECT_ZIP ? readFileSync(process.env.PROJECT_ZIP) : zip("../guides/source/example");

let page: Page;
let errors: string[];
let project = "";

const open = (place: string) => page.getByRole("navigation", { name: "Project" }).getByRole("link", { name: place, exact: true }).click();
const heading = (name: string | RegExp) => expect(page.getByRole("heading", { level: 1, name })).toBeVisible();

test.beforeAll(async ({ browser, baseURL }) => {
  const context = await browser.newContext({ extraHTTPHeaders: { origin: new URL(baseURL ?? "").origin } });
  const send = async (method: string, path: string, data?: unknown) => {
    const reply = await context.request.fetch(`/api${path}`, { method, data });
    expect(reply.ok(), `${method} ${path}: ${await reply.text()}`).toBeTruthy();
    return reply;
  };
  await send("POST", "/auth/signup", { name: `second-${randomBytes(4).toString("hex")}`, password: PASSWORD });
  project = (await (await send("POST", "/projects/upload?name=my-shop.zip", bundle)).json()).id;
  await expect.poll(async () => (await (await send("GET", `/projects/${project}`)).json()).state, { timeout: 60_000 }).toBe("ready");
  await send("PUT", "/ai", { service: "ollama" });
  await send("PATCH", `/projects/${project}`, { ai_allowed: true });
  await context.setExtraHTTPHeaders({});
  page = await context.newPage();
  errors = listen(page);
});
test.afterEach(() => {
  expect.soft(errors.splice(0), "errors in the browser").toEqual([]);
});
test.afterAll(async () => {
  await page.request.delete("/api/auth/me", { data: { password: PASSWORD }, headers: { origin: new URL(page.url()).origin } });
  await page.close();
});

test("a mock interview gives feedback only at the end", async () => {
  await page.goto(`/projects/${project}/practice`);
  await page.getByRole("button", { name: /^Start, .* Real conditions$/ }).click();
  await page.waitForURL("**/practice/*");
  await heading(/Tell me about this project/);
  const over = page.getByRole("heading", { level: 1, name: /hold in an interview|The interview is over/ });
  for (let turn = 0; turn < 24; turn++) {
    const send = page.getByRole("button", { name: "Send my answer" });
    const skip = page.getByRole("button", { name: "I don't know" });
    await expect(send.or(skip).or(over).first()).toBeVisible();
    if (await over.isVisible()) break;
    await expect(page.getByText("in your answer")).toHaveCount(0);
    if (await skip.isVisible()) {
      await skip.click();
      await expect(skip).toHaveCount(0);
    } else {
      await page.getByRole("textbox").fill("I would explain the main parts, then the data, and one thing that I would improve.");
      if (!turn) await look(page, "22-interview");
      await send.click();
      await expect(send).toHaveCount(0);
    }
  }
  await expect(over).toBeVisible();
  await look(page, "23-interview-over");
});

test("progress and plan", async () => {
  await page.goto(`/projects/${project}/progress`);
  await heading("Progress");
  await expect(page.getByText(/questions defended/)).toBeVisible();
  await look(page, "24-progress");
  await open("Plan");
  await page.getByLabel("Day of the interview").fill(new Date(Date.now() + 9 * 86_400_000).toLocaleDateString("sv"));
  await page.getByLabel("Minutes per day").fill("40");
  await look(page, "25-plan-form");
  await page.getByRole("button", { name: "Make my plan" }).click();
  await expect(page.getByRole("heading", { name: /^Today/ })).toBeVisible();
  await look(page, "26-plan");
});

test("introduction, decisions and resume", async () => {
  await open("Introduction");
  await page.getByLabel("Your words").fill("I built a shop because small makers had no simple way to sell.");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("button", { name: "Saved" })).toBeVisible();
  await look(page, "27-introduction");
  await page.reload();
  await expect(page.getByLabel("Your words")).toHaveValue(/small makers/);
  await open("Decisions");
  await page.locator("summary").first().click();
  await page.getByLabel("Why did you choose it?").first().fill("I knew it from a course.");
  await page.locator("details[open]").getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("1 of 3 answers")).toBeVisible();
  await look(page, "28-decisions");
  await open("Resume check");
  await page
    .getByLabel(/What your resume says/)
    .fill("Built a shop with Express and MongoDB\nMoved it from Django and made it 40% faster\nWorked in a team");
  await page.getByRole("button", { name: "Check my claims" }).click();
  await expect(page.getByLabel("Not found")).toBeVisible();
  await look(page, "29-resume");
});

test("these pages were usable in the dark, on a phone and with a screen reader", () => {
  expect(problems).toEqual([]);
});
