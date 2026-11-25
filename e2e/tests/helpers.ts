import { type Browser, expect, type Page } from "@playwright/test";

export const LIVE = { timeout: 3_000 };

export async function signedIn(browser: Browser, name: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await page.goto("/");
  await page.getByRole("button", { name: new RegExp(`^${name}`) }).click();
  await expect(page).toHaveURL(/\/teams\//);
  return page;
}
