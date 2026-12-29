import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

const RULES = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const SHOTS = process.env.SHOTS; // a folder for pictures of every page

/** Errors of the page, broken security rules included. */
export function listen(page: Page): string[] {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(String(error)));
  page.on("console", (entry) => {
    // A refused login and similar are part of the test, and the browser reports each of them.
    if (entry.type() === "error" && !/Failed to load resource/.test(entry.text())) errors.push(entry.text());
  });
  return errors;
}

/** What `look` found. Checked at the end, so that one bad colour doesn't stop the whole journey. */
export const problems: string[] = [];

/** Every page has to be usable by everyone: with a screen reader, in the dark, and on a phone. */
export async function look(page: Page, name: string) {
  await expect(page.getByRole("status").filter({ hasText: /Loading/ })).toHaveCount(0);
  for (const colorScheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme });
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))); // painted
    const { violations } = await new AxeBuilder({ page }).withTags(RULES).exclude("nextjs-portal").analyze();
    const found = violations.map(
      (one) =>
        `${one.id}: ${one.nodes
          .map((node) => `${node.target} ${node.any[0]?.message ?? ""}`)
          .slice(0, 4)
          .join(" | ")}`,
    );
    problems.push(...found.map((text) => `${name}, ${colorScheme}: ${text}`));
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}-wide-${colorScheme}.png` });
  }
  await page.setViewportSize({ width: 375, height: 760 });
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  if (width > 375) problems.push(`${name}: ${width} pixels wide on a phone with 375`);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}-phone.png` });
  await page.emulateMedia({ colorScheme: "light" });
  await page.setViewportSize({ width: 1280, height: 860 });
}
