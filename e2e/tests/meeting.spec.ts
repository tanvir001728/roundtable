import { expect, type Page, test } from "@playwright/test";

import { LIVE, signedIn } from "./helpers";

const rate = (page: Page, value: string) =>
  page
    .getByRole("group", { name: "Your rating, from 1 to 10" })
    .getByRole("button", { name: value, exact: true })
    .click();

test("a second browser follows the facilitator from start to summary", async ({ browser }) => {
  const casey = await signedIn(browser, "Casey Cho");
  const blake = await signedIn(browser, "Blake Brooks");

  await casey.goto("/teams/team_lead/meeting");
  await casey.getByRole("button", { name: "Start meeting" }).click();
  await expect(casey.getByTestId("current-section")).toHaveText("Scorecard");

  await blake.goto("/teams/team_lead/meeting");
  await blake.getByRole("button", { name: "Join meeting" }).click();
  await expect(casey.getByRole("list", { name: "Attendees" })).toContainText("Blake Brooks", LIVE);

  await casey.getByRole("button", { name: "Next section" }).click();
  await expect(blake.getByTestId("current-section")).toHaveText("IDS", LIVE);
  await casey.getByRole("button", { name: "Next section" }).click();
  await expect(blake.getByTestId("current-section")).toHaveText("Conclude", LIVE);

  await rate(casey, "8");
  await rate(blake, "9");
  await expect(casey.getByRole("list", { name: "Ratings by attendee" })).toContainText("9", LIVE);
  await expect(blake.getByText("Average 8.5")).toBeVisible(LIVE);

  await casey.getByRole("button", { name: "End meeting" }).click();
  await casey.getByRole("dialog").getByRole("button", { name: "End meeting" }).click();
  for (const page of [casey, blake]) {
    await expect(page.getByRole("heading", { name: "Meeting summary" })).toBeVisible(LIVE);
    await expect(page.getByText("8.5", { exact: true })).toBeVisible();
  }
});
