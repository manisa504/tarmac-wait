import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
const APP = process.env.DEMO_URL ?? "http://127.0.0.1:8785/";
for (const [name, width, height] of [["computer", 1280, 850], ["phone", 390, 844]]) {
  test(`replay works on a ${name}`, async ({ page }) => {
    const errors = []; page.on("console", (m) => m.type() === "error" && errors.push(m.text())); page.on("pageerror", (e) => errors.push(String(e)));
    await page.setViewportSize({ width, height }); await page.goto(APP);
    await page.getByLabel("Airport").selectOption("ATL"); await expect(page).toHaveURL(/ATL-/);
    await expect(page.locator(".flights li").first()).toContainText("minutes off the gate");
    await expect(page.locator(".truth")).toHaveCount(0);
    await page.getByRole("button", { name: "Show what happened" }).click(); await expect(page.locator(".truth").first()).toBeVisible();
    const before = await page.locator("output").textContent(); await page.getByRole("button", { name: "Play" }).click();
    await expect(page.locator("output")).not.toHaveText(before); await page.getByRole("button", { name: "Pause" }).click();
    for (const scheme of ["light", "dark"]) for (const view of ["#/", "#/record", "#/method"]) {
      await page.emulateMedia({ colorScheme: scheme }); await page.goto(APP + view); await page.waitForTimeout(600);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
      const result = await new AxeBuilder({ page }).analyze(); expect(result.violations.map((v) => `${scheme} ${view} ${v.id}: ${v.nodes[0].target}`)).toEqual([]);
    }
    expect(errors).toEqual([]);
  });
}
for (const [name, width, height] of [["computer", 1280, 850], ["phone", 390, 844]]) {
  test(`story page works on a ${name}`, async ({ page }) => {
    const errors = []; page.on("pageerror", (e) => errors.push(String(e))); page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    await page.setViewportSize({ width, height }); await page.emulateMedia({ reducedMotion: "reduce" }); await page.goto("http://127.0.0.1:8787/");
    await expect(page.locator("html")).toHaveAttribute("data-ready", "yes");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
    await page.getByRole("button", { name: "30 minutes" }).click(); await expect(page.locator("#dots-text")).toContainText("about 4 went back");
    await page.getByRole("tab", { name: "Failure" }).click();
    await expect(page.locator("#p-failure")).toBeVisible(); await expect(page.locator("#p-system")).toBeHidden();
    await page.locator("#p-failure button").click(); await expect(page.locator("dialog")).toBeVisible(); await page.keyboard.press("Escape");
    const length = await page.locator("#movie").evaluate((v) => new Promise((ok, no) => { v.onloadedmetadata = () => ok(v.duration); v.onerror = no; v.preload = "metadata"; v.load(); }));
    expect(Math.round(length)).toBe(76);
    const result = await new AxeBuilder({ page }).analyze(); expect(result.violations.map((v) => `${v.id}: ${v.nodes[0].target}`)).toEqual([]); expect(errors).toEqual([]);
  });
}
