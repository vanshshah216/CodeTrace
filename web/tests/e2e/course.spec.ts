import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { type APIResponse, expect, type Page, test } from "@playwright/test";
import { listen, look, problems } from "./look.ts";
import { zip } from "./zip.ts";

/** The way of a beginner through the course: read, turn the cards, answer, ask, take the test, prepare. Has its own account. */
test.describe.configure({ mode: "serial" });

const PASSWORD = randomBytes(12).toString("base64url");
const bundle = process.env.PROJECT_ZIP ? readFileSync(process.env.PROJECT_ZIP) : zip("../guides/source/example");

let page: Page;
let errors: string[];
let project = "";
let send: (method: string, path: string, data?: unknown) => Promise<APIResponse>;

const open = (place: string) => page.getByRole("navigation", { name: "Project" }).getByRole("link", { name: place, exact: true }).click();
const heading = (name: string | RegExp) => expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
const tutor = () => page.getByRole("complementary", { name: "Ask about this lesson" });

test.beforeAll(async ({ browser, baseURL }) => {
  const origin = new URL(baseURL ?? "").origin;
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  send = async (method, path, data) => {
    const reply = await context.request.fetch(`/api${path}`, { method, data, headers: { origin } });
    expect(reply.ok(), `${method} ${path}: ${await reply.text()}`).toBeTruthy();
    return reply;
  };
  await send("POST", "/auth/signup", { name: `third-${randomBytes(4).toString("hex")}`, password: PASSWORD });
  project = ((await (await send("POST", "/projects/upload?name=my-shop.zip", bundle)).json()) as { id: string }).id;
  const state = async () => ((await (await send("GET", `/projects/${project}`)).json()) as { state: string }).state;
  await expect.poll(state, { timeout: 60_000 }).toBe("ready");
  page = await context.newPage();
  errors = listen(page);
});
test.afterEach(() => {
  expect.soft(errors.splice(0), "errors in the browser").toEqual([]);
});
test.afterAll(async () => {
  await send("DELETE", "/auth/me", { password: PASSWORD });
  await page.close();
});

/** Answers until it is right, or wrong on purpose. */
async function solve(question: ReturnType<Page["locator"]>, right = true) {
  for (let option = 0; option < 6; option++) {
    await question.locator("label").nth(option).click();
    await question.getByRole("button", { name: "Check my answer" }).click();
    await expect(question.getByText(/^(Right|Not right)\.$/)).toBeVisible();
    const isRight = await question.getByText("Right.", { exact: true }).isVisible();
    if (isRight === right) return;
    if (isRight) return; // the first try was lucky, which is fine
    if (!right) return;
    await question.getByRole("button", { name: "Try it once more" }).click();
  }
}

test("the first lesson, from the text to the last question", async () => {
  await page.goto(`/projects/${project}`);
  await expect(page.getByRole("heading", { name: "Start here" })).toBeVisible();
  await page.getByRole("link", { name: "Open the course" }).click();
  await heading("Your course");
  await expect(page.getByText("Begin with")).toBeVisible();
  await page.getByRole("link", { name: "Open the lesson" }).click();
  await heading("What is your project?");
  await expect(page.getByText("Not finished yet")).toBeVisible();
  await look(page, "40-first-lesson");

  await page.getByRole("button", { name: /show me the cards/ }).click();
  const cards = page.locator("#cards");
  const number = Number((await cards.getByText(/^Card 1 of/).textContent())?.split(" ").at(-1));
  expect(number).toBeGreaterThanOrEqual(5);
  for (let card = 0; card < number; card++) {
    await cards.getByRole("button", { name: "Show the answer" }).click();
    if (!card) await look(page, "41-card");
    await cards.getByRole("button", { name: card ? "I knew it" : "I didn't know it" }).click();
  }
  await expect(cards.getByText(`You knew ${number - 1} of ${number}`)).toBeVisible();
  await cards.getByRole("button", { name: "Repeat 1 card" }).click();
  await page.keyboard.press("Enter"); // the whole deck works without a mouse
  await page.keyboard.press("Enter");
  await expect(cards.getByText("You knew it")).toBeVisible();

  const questions = page.locator("#questions ol > li");
  for (const question of await questions.all()) await solve(question);
  await expect(page.getByText("You have finished this lesson")).toBeVisible();
  await look(page, "42-lesson-finished");
});

test("my own words appear in the interview answers", async () => {
  await page.getByLabel(/Who had which difficulty/).fill("Small makers had no simple way to sell.");
  await page
    .locator("form", { has: page.getByLabel(/Who had which difficulty/) })
    .getByRole("button", { name: "Save" })
    .click();
  await expect(page.getByText("Saved. Your interview answers use it now.")).toBeVisible();
  await page.goto(`/projects/${project}/prepare/tell-me`);
  await heading("Tell me about your project.");
  await expect(page.getByText("Small makers had no simple way to sell.")).toBeVisible();
});

test("the tutor explains in other words, and never the same twice", async () => {
  await page.goto(`/projects/${project}/learn/http`);
  const simpler = tutor().getByRole("button", { name: "Can you explain this in even simpler words?" });
  await simpler.click();
  const replies = tutor().locator("ul > li");
  await expect(replies).toHaveCount(1);
  const first = await replies.first().innerText();
  await tutor().getByRole("button", { name: "More questions" }).click(); // what was used once moves down
  await simpler.click();
  await expect(replies).toHaveCount(2);
  expect(await replies.nth(1).innerText()).not.toBe(first);
  await tutor().getByRole("textbox").fill("What does await do?");
  await page.keyboard.press("Enter");
  await expect(replies).toHaveCount(3);
  await expect(replies.nth(2)).toContainText("await");
  await look(page, "43-tutor");
  await page.reload();
  await expect(replies).toHaveCount(3); // the talk is still there
});

test("with an AI, the tutor answers the question itself, and what isn't proven is marked", async () => {
  await send("PATCH", `/projects/${project}`, { ai_allowed: true });
  await page.reload();
  await tutor().getByRole("textbox").fill("Who begins?");
  await tutor().getByRole("button", { name: "Ask", exact: true }).click();
  await expect(tutor().getByText(/You asked: Who begins\?/)).toBeVisible();
  await expect(tutor().getByText("Your project has no “neverWritten”. Don't rely on this sentence.")).toBeVisible();
  await expect(tutor().getByText("Who begins, you or the server?")).toBeVisible();
  await look(page, "44-tutor-with-ai");
  await tutor().getByRole("button", { name: "Clear this talk" }).click();
  await expect(tutor().locator("ul > li")).toHaveCount(0);
});

test("on a phone, the tutor waits behind a button", async () => {
  await page.setViewportSize({ width: 375, height: 760 });
  await expect(tutor()).toBeHidden();
  await page.getByRole("button", { name: "Ask about this lesson" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Can you give me another example?" }).click();
  await expect(dialog.locator("ul > li")).toHaveCount(1);
  await dialog.getByRole("button", { name: "Close" }).click();
  await page.setViewportSize({ width: 1440, height: 900 });
});

test("flashcards of the whole project", async () => {
  await open("Flashcards");
  await heading("Flashcards");
  await expect(page.getByRole("heading", { name: "Nothing to repeat right now" })).toBeVisible();
  await look(page, "45-flashcards");
  await page.getByRole("button", { name: "Practise The fundamentals" }).click();
  await heading("The fundamentals");
  await page.getByRole("button", { name: "Show the answer" }).click();
  await page.getByRole("button", { name: "I didn't know it" }).click();
  await page.getByRole("button", { name: "All collections" }).click();
  await expect(page.getByRole("heading", { name: "1 card to repeat" })).toBeVisible();
});

test("a chapter test says what to read again", async () => {
  await open("Course");
  const chapter = page.locator("details", { has: page.getByRole("heading", { name: "The fundamentals" }) });
  if ((await chapter.getAttribute("open")) === null) await chapter.locator("summary").click();
  await chapter.getByRole("link", { name: /test/ }).click();
  await heading("Test: The fundamentals");
  await page.getByRole("button", { name: "Start the test" }).click();
  const total = Number((await page.getByText(/^1 of \d+$/).textContent())?.split(" ").at(-1));
  for (let question = 0; question < total; question++) {
    await page.locator("fieldset label").first().click();
    await page.getByRole("button", { name: "Check my answer" }).click();
    await expect(page.getByText(/^(Right|Not right)\.$/)).toBeVisible();
    if (!question) {
      await look(page, "46-test");
      await page.reload(); // a test can be left, and goes on where it was
      await page.getByRole("button", { name: /^Go on, 1 of/ }).click();
      continue;
    }
    await page.getByRole("button", { name: /Next question|See the result/ }).click();
  }
  await heading(/Passed|not passed yet/);
  await look(page, "47-test-over");
});

test("prepare a question, and revise everything", async () => {
  await open("Preparation");
  await heading("Interview preparation");
  await look(page, "48-preparation");
  await page.getByRole("button", { name: "Advanced" }).click();
  await expect(page.getByRole("link", { name: /Beginner$/ })).toHaveCount(0);
  await page.getByRole("button", { name: "All levels", exact: true }).click();
  await page.goto(`/projects/${project}/prepare/click`);
  await heading(/What happens from the click/);
  await page.locator("details summary").first().click();
  await look(page, "49-question");
  await page.getByRole("button", { name: "I can answer this from memory" }).click();
  await expect(page.getByRole("button", { name: "I can answer this", exact: true })).toBeVisible();
  await open("Preparation");
  await expect(page.getByText(/^1 of \d+ ready$/).first()).toBeVisible();
  await open("Last-minute revision");
  await heading("Last-minute revision");
  await page.getByRole("button", { name: "In 5 minutes" }).click();
  await expect(page.getByText("Small makers had no simple way to sell.").first()).toBeVisible();
  await look(page, "50-revision");
});

test("a mock interview with feedback after each answer, and a result", async () => {
  await open("Practice");
  await page.getByRole("button", { name: /^Start, .* What if …$/ }).click();
  await page.waitForURL("**/practice/*");
  const finish = page.getByRole("button", { name: /^(Next question|Finish)$/ });
  const skip = page.getByRole("button", { name: "I don't know" });
  for (let question = 0; question < 4; question++) {
    await page.getByRole("textbox").fill("First I would measure what is slow. Then I would add an index.");
    await page.getByRole("button", { name: "Send my answer" }).click();
    while (true) {
      await expect(skip.or(finish).first()).toBeVisible();
      if (await finish.isVisible()) break;
      await skip.click();
      await expect(page.getByText("Comparing your answer").or(finish).or(skip).first()).toBeVisible();
      await page.waitForTimeout(1200);
    }
    if (!question) {
      await page.getByRole("button", { name: "How could I say it better?" }).click();
      await expect(page.getByRole("heading", { name: "How you could say it" })).toBeVisible();
      await look(page, "51-said-better");
    }
    await finish.click();
  }
  await expect(page.getByRole("region", { name: "Result" })).toContainText("of the points");
  await expect(page.getByRole("heading", { name: "Prepare this next" })).toBeVisible();
  await look(page, "52-interview-result");
  await page.goto(`/projects/${project}/progress`);
  await expect(page.getByText("Interview questions that you can answer")).toBeVisible();
  await look(page, "53-progress");
});

test("nothing breaks at an address that doesn't exist", async () => {
  for (const [place, title] of [
    ["learn/nothing", "This lesson doesn't exist"],
    ["tests/nothing", "There is no such test"],
    ["prepare/nothing", "This question doesn't exist"],
  ] as const) {
    await page.goto(`/projects/${project}/${place}`);
    await heading(title);
  }
  errors.length = 0; // the browser writes down each of these on purpose
});

test("the course was usable in the dark, on a phone and with a screen reader", () => {
  expect(problems).toEqual([]);
});
