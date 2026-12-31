import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { expect, type Page, test } from "@playwright/test";
import { listen, look, problems } from "./look.ts";
import { zip } from "./zip.ts";

/** One person, from the first visit to the deleted account. The steps build on each other. */
test.describe.configure({ mode: "serial" });

const NAME = `visitor-${randomBytes(4).toString("hex")}`;
const PASSWORD = randomBytes(12).toString("base64url");
const NEXT_PASSWORD = randomBytes(12).toString("base64url");
const bundle = process.env.PROJECT_ZIP ? readFileSync(process.env.PROJECT_ZIP) : zip("../guides/source/example");

let page: Page;
let errors: string[];
let project = "";
let code = "";

const open = (place: string) => page.getByRole("navigation", { name: "Project" }).getByRole("link", { name: place, exact: true }).click();
const heading = (name: string | RegExp) => expect(page.getByRole("heading", { level: 1, name })).toBeVisible();

test.beforeAll(async ({ browser }) => {
  const context = await browser.newContext();
  page = await context.newPage();
  errors = listen(page);
});
test.afterEach(() => {
  expect.soft(errors.splice(0), "errors in the browser").toEqual([]);
});
test.afterAll(() => page.close());

test("the start page and the numbers are open to everyone", async () => {
  await page.goto("/");
  await heading(/Can you defend it/);
  await look(page, "01-start");
  await page.getByRole("link", { name: "How often is it right?" }).click();
  await heading("How often is it right?");
  await look(page, "02-accuracy");
  await page.goto("/nowhere");
  await heading(/./);
  await look(page, "03-not-found");
});

test("without an account, private pages lead to the login", async () => {
  await page.goto("/projects");
  await page.waitForURL("**/login?next=*");
  await look(page, "04-login");
  await page.getByLabel("Username").fill("nobody-here");
  await page.getByLabel("Password", { exact: true }).fill("not the password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("alert").filter({ hasText: /./ }).first()).toBeVisible();
});

test("sign up and keep the recovery code", async () => {
  await page.goto("/signup");
  await page.getByLabel("Username").fill(NAME);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await heading("Keep this recovery code");
  code = (await page.locator("code").textContent()) ?? "";
  expect(code).toMatch(/^\w{5}(-\w{5})+$/);
  await look(page, "05-recovery-code");
  await expect(page.getByRole("button", { name: "Continue" })).toBeDisabled();
  await page.getByLabel(/I wrote it down/).check();
  await page.getByRole("button", { name: "Continue" }).click();
  await page.waitForURL("**/projects");
  await look(page, "06-no-projects");
});

test("import a project", async () => {
  await page.goto("/projects/new");
  await look(page, "07-import");
  await page
    .getByLabel(/Choose a ZIP file/)
    .setInputFiles({ name: "notes.zip", mimeType: "application/zip", buffer: Buffer.from("no ZIP") });
  await expect(page.getByText(/ZIP/).last()).toBeVisible();
  await page.goto("/projects/new");
  await page.getByLabel(/Choose a ZIP file/).setInputFiles({ name: "my-shop.zip", mimeType: "application/zip", buffer: bundle });
  await page.waitForURL(/\/projects\/[0-9a-f-]{36}$/);
  project = page.url().split("/").at(-1) ?? "";
  await expect(page.getByRole("heading", { name: "Start here" })).toBeVisible({ timeout: 60_000 });
  await look(page, "08-overview");
});

test("read the whole project explained", async () => {
  await open("Whole project");
  await heading("The whole project, explained");
  for (const name of ["How it works", "One way through the whole project", "Every part of the code"])
    await expect(page.getByRole("heading", { level: 2, name })).toBeVisible();
  await look(page, "08b-whole-project");
  await page.getByRole("searchbox", { name: /^Search files/ }).fill("models");
  await expect(page.locator("#parts li").first()).toContainText(/models/i);
  await page.getByRole("searchbox", { name: /^Search files/ }).fill("nothing-like-this");
  await expect(page.getByText("Nothing here fits")).toBeVisible();
  await page.locator("#example").getByRole("button", { name: "Let me explain it" }).click();
  await page.waitForURL("**/practice/*");
  await heading(/Explain|What happens/);
  await page.goto(`/projects/${project}/explained`);
  await page.locator("#example").getByRole("link", { name: /:\d+$/ }).first().click();
  await page.waitForURL(/\/code\?path=.+&line=\d+/);
});

test("follow a request to the database, and into the code", async () => {
  await open("Requests");
  await heading("Requests");
  await look(page, "09-requests");
  await page.getByRole("searchbox", { name: "Search requests" }).fill("orders");
  await page
    .getByRole("link", { name: /POST .*orders/ })
    .first()
    .click();
  await expect(page.getByText("The server receives it")).toBeVisible();
  await expect(page.getByText("Runs before the handler").first()).toBeVisible();
  await page.locator("main ol").getByRole("link", { name: /:\d+$/ }).first().click();
  await page.waitForURL(/\/code\?path=.+&line=\d+/);
  await expect(page.getByRole("region", { name: /^Code of/ })).toBeVisible();
  await look(page, "10-code");
});

test("each line of code in plain words", async () => {
  await open("Code");
  const code = page.getByRole("region", { name: /^Code of/ });
  const sentences = code.locator("p");
  await expect(sentences.first()).toBeVisible();
  await page.getByLabel("Explain each line in plain words").uncheck();
  await expect(sentences).toHaveCount(0);
  await page.getByLabel("Explain each line in plain words").check();
  await expect(sentences.first()).toBeVisible();
  await code.locator("p").getByRole("link").first().click();
  await page.waitForURL(/\/learn\/[a-z-]+$/);
  await expect(page.getByRole("heading", { name: "In your project" })).toBeVisible();
});

test("learn the ideas behind the project", async () => {
  await open("Lessons");
  await heading("Learn");
  await expect(page.getByText("In your project", { exact: true }).first()).toBeVisible();
  await look(page, "10b-lessons");
  const search = page.getByRole("searchbox", { name: "Search lessons and words" });
  await search.fill("cookie");
  await expect(page.getByRole("heading", { name: "Words" })).toBeVisible();
  await expect(page.locator("dt", { hasText: /^cookie/i })).toBeVisible();
  await search.fill("nothing-like-this");
  await expect(page.getByText("Nothing here explains")).toBeVisible();
  await search.fill("");
  await page.getByRole("link", { name: /^REST: designing an API/ }).click();
  await heading("REST: designing an API");
  await page.getByText("Points of a good answer").first().click();
  await expect(page.locator("details[open] li").first()).toBeVisible();
  await look(page, "10c-lesson");
  await page.getByRole("button", { name: "Ask me about this" }).click();
  await page.waitForURL("**/practice/*");
  await expect(page.getByRole("textbox")).toBeVisible();
  await page.goto(`/projects/${project}/learn/no-such-lesson`);
  await heading("This lesson doesn't exist");
});

test("the system design of the project", async () => {
  await open("System design");
  await heading("System design");
  for (const name of ["What it has to do", "Rough numbers", "The parts", "What isn't there yet"])
    await expect(page.getByRole("heading", { level: 2, name })).toBeVisible();
  await look(page, "10d-system-design");
  await page.getByLabel("People a day").selectOption({ label: "1 million" });
  await page.getByLabel("Requests from each person").fill("10");
  await expect(page.getByText("10 million requests a day")).toBeVisible();
  await expect(page.getByText("500 per second", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Practise system design" }).click();
  await page.waitForURL("**/practice/*");
  await page.goto(`/projects/${project}`);
});

test("learn about the technologies", async () => {
  await open("Technologies");
  await heading("Technologies");
  await page.getByText("Interview questions, with the points of a good answer").first().click();
  await expect(page.locator("details[open] li li").first()).toBeVisible();
  await look(page, "11-technologies");
});

test("a quiz, with the keyboard", async () => {
  await open("Practice");
  await heading("Practice");
  await look(page, "12-practice");
  await page
    .getByRole("button", { name: /^Start, 10/ })
    .first()
    .click();
  await page.waitForURL("**/practice/*");
  for (let question = 0; question < 10; question++) {
    const options = page.locator("main li button[aria-pressed]");
    await expect(options.first()).toBeEnabled();
    const ordered = await page.getByText("Click the steps in the order").isVisible();
    if (question === 0) {
      await page.keyboard.press("a");
      await expect(options.first()).toHaveAttribute("aria-pressed", "true");
      await look(page, "13-question");
    }
    if (ordered) for (const option of await options.all()) await option.click();
    else if (question) await options.first().click();
    if (question % 2) await page.getByRole("button", { name: "Check my answer" }).click();
    else {
      await page.locator("h1").click();
      await page.keyboard.press("Enter");
    }
    await expect(page.getByRole("heading", { level: 2, name: /^(Right|Not right)$/ })).toBeVisible();
    if (question === 0) await look(page, "14-solution");
    if (question === 1) {
      await page.getByRole("button", { name: "I disagree" }).click();
      await page.getByRole("button", { name: "The solution" }).click();
      await expect(page.getByText("You disagreed. This no longer counts.")).toBeVisible();
    }
    await page.getByRole("button", { name: /Next question|Finish/ }).click();
  }
  await heading(/of 9 right/);
  await look(page, "15-quiz-over");
});

test("without an AI, compare the answer yourself", async () => {
  await page.goto(`/projects/${project}`);
  await page.getByRole("button", { name: "Introduce my project" }).click();
  await page.waitForURL("**/practice/*");
  await page.getByRole("textbox").focus();
  await page.keyboard.insertText("long ".repeat(640)); // 3,200 characters, and 3,000 are possible
  await expect(page.getByText("This is as long as an answer can be.")).toBeVisible();
  expect((await page.getByRole("textbox").inputValue()).length).toBe(3000);
  await page.getByRole("textbox").fill("It is a shop. I built the server with Express, and React shows the products.");
  await page.getByRole("button", { name: "Send my answer" }).click();
  await expect(page.getByRole("heading", { name: "Compare your answer" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Save my marks" })).toBeDisabled();
  await look(page, "16-mark-yourself");
  for (const choice of await page.getByText("I left it out").all()) await choice.click();
  await page.getByText("I said it").first().click();
  await page.getByRole("button", { name: "Save my marks" }).click();
  await expect(page.getByText(/by your own marks/)).toBeVisible();
  await expect(page.getByText(/An AI compared them/)).toHaveCount(0);
});

test("the AI is there without a key, and I allow it for this project", async () => {
  await page.goto("/settings");
  await expect(page.getByText(/is ready, and you need no key/)).toBeVisible();
  await look(page, "17-settings");
  await page.getByText("Use a key of my own instead").click();
  await expect(page.getByLabel("API key")).toBeVisible();
  await page.goto(`/projects/${project}/practice`);
  await expect(page.getByRole("heading", { name: /AI for this project: off/ })).toBeVisible();
  await look(page, "17b-practice-without-permission");
  await page.getByRole("button", { name: "Allow AI" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await look(page, "18-permission");
  await page.getByRole("button", { name: "Allow for this project" }).click();
  await expect(page.getByRole("button", { name: "Allow AI" })).toHaveCount(0);
  await page.goto(`/projects/${project}`);
  await expect(page.getByRole("heading", { name: /AI for this project: on/ })).toBeVisible();
});

test("explain a request, answer the follow-ups, and read the marks", async () => {
  await page.goto(`/projects/${project}/requests`);
  await page
    .getByRole("link", { name: /POST .*orders/ })
    .first()
    .click();
  await page.getByRole("button", { name: "Let me explain it" }).click();
  await page.waitForURL("**/practice/*");
  await page.getByRole("textbox").fill("The request reaches the server. Then `protect` runs before the handler.");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByRole("button", { name: "Reply" })).toBeVisible();
  await look(page, "19-follow-up");
  await page.getByRole("textbox").fill("I think the order is saved.");
  await page.getByRole("button", { name: "Reply" }).click();
  await page.getByRole("button", { name: "I don't know" }).click();
  await expect(page.getByText(/facts in your answer/)).toBeVisible();
  await expect(page.getByText(/An AI compared them, so a verdict can be wrong/)).toBeVisible();
  await look(page, "20-marks");
  await page.getByRole("button", { name: "Explain this code to me" }).click();
  await expect(page.getByRole("heading", { name: "How this code works" })).toBeVisible();
  await expect(page.getByText(/^This line calls/).first()).toBeVisible();
  await look(page, "21-explanation");
});

test("on a phone, the menu opens and closes", async () => {
  await page.setViewportSize({ width: 375, height: 760 });
  await page.goto(`/projects/${project}`);
  await page.getByRole("button", { name: "Project menu" }).click();
  await open("Progress");
  await heading("Progress");
  await expect(page.getByRole("navigation", { name: "Project" })).toBeHidden();
  await page.setViewportSize({ width: 1280, height: 860 });
});

test("a forgotten password", async () => {
  await page.context().clearCookies();
  await page.goto("/recover");
  await page.getByLabel("Username").fill(NAME);
  await page.getByLabel("Recovery code").fill(code);
  await page.getByLabel("New password").fill(NEXT_PASSWORD);
  await look(page, "30-recover");
  await page.getByRole("button", { name: "Set password" }).click();
  await heading("Keep this recovery code");
  await page.getByLabel(/I wrote it down/).check();
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("my-shop").first()).toBeVisible();
  await look(page, "31-projects");
});

test("log out, and never be sent to a foreign page", async () => {
  await page.route("**/api/auth/logout", (route) => route.abort());
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByText("You are still logged in")).toBeVisible();
  await page.unroute("**/api/auth/logout");
  await page.getByRole("button", { name: "Log out" }).click();
  await heading(/Can you defend it/);
  await page.goBack();
  await page.waitForURL("**/login?next=*");
  await expect(page.getByText("my-shop")).toHaveCount(0);
  for (const trap of ["//example.com", "https://example.com", "/\\example.com", "javascript:alert(1)", "/\t/example.com"]) {
    await page.context().clearCookies();
    await page.goto(`/login?next=${encodeURIComponent(trap)}`);
    await page.getByLabel("Username").fill(NAME);
    await page.getByLabel("Password", { exact: true }).fill(NEXT_PASSWORD);
    await page.getByRole("button", { name: "Log in" }).click();
    await expect(page.getByText("my-shop").first()).toBeVisible();
    expect(new URL(page.url()).pathname).toBe("/projects");
  }
});

test("delete the project and the account", async () => {
  await page.goto(`/projects/${project}`);
  await page.getByRole("button", { name: "Delete project" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Delete project" }).click();
  await page.waitForURL("**/projects");
  await expect(page.getByText("my-shop")).toHaveCount(0);
  await page.goto("/settings");
  await page.getByRole("button", { name: "Delete my account" }).click();
  await page.getByLabel("Your password").fill(NEXT_PASSWORD);
  await page.getByRole("button", { name: "Delete my account forever" }).click();
  await heading(/Can you defend it/);
  await page.goto("/login");
  await page.getByLabel("Username").fill(NAME);
  await page.getByLabel("Password", { exact: true }).fill(NEXT_PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("alert").filter({ hasText: /./ }).first()).toBeVisible();
});

test("every page was usable in the dark, on a phone and with a screen reader", () => {
  expect(problems).toEqual([]);
});
