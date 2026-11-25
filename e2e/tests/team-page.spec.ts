import { expect, test } from "@playwright/test";

import { LIVE, signedIn } from "./helpers";

test("a score saved in one browser appears in another without a reload", async ({ browser }) => {
  const casey = await signedIn(browser, "Casey Cho");
  const blake = await signedIn(browser, "Blake Brooks");
  await casey.goto("/teams/team_lead");
  await blake.goto("/teams/team_lead");

  const value = String(600 + (Date.now() % 300));
  const cell = /^Cash on hand, week of Nov 9:/;
  await blake.getByRole("button", { name: cell }).click();
  const input = blake.getByRole("textbox", { name: "Score for Cash on hand, week of Nov 9" });
  await input.fill(value);
  await input.press("Enter");

  await expect(casey.getByRole("button", { name: cell })).toContainText(value, LIVE);
});
