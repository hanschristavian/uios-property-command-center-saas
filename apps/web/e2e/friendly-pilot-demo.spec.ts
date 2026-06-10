import { expect, test } from "@playwright/test";

const routes = [
  { path: "/dashboard", heading: "Agent Today" },
  { path: "/imports", heading: "Imports" },
  { path: "/listings", heading: "Listings" },
  { path: "/buyer-requests", heading: "Buyer Requests" },
  { path: "/matches", heading: "Matches" },
  { path: "/deal-radar", heading: "Deal Radar" },
  { path: "/waba-inbox", heading: "WABA Inbox" },
  { path: "/approvals", heading: "Approvals" },
  { path: "/manager", heading: "Manager" },
  { path: "/hq", heading: "HQ" }
];

test.describe("friendly pilot demo routes", () => {
  for (const route of routes) {
    test(`${route.path} loads without unsafe outbound controls`, async ({ page }) => {
      await page.goto(route.path);
      await expect(page.getByRole("heading", { name: new RegExp(route.heading, "i") }).first()).toBeVisible();

      const body = page.locator("body");
      await expect(body).not.toContainText(/Application error|Internal Server Error|This page could not be found/i);
      await expect(body).not.toContainText(/api_unavailable|api_http_5\d\d/i);

      const activeSendButtons = await page
        .getByRole("button", { name: /^(send|auto-send|send message|kirim)$/i })
        .evaluateAll((buttons) => buttons.filter((button) => !(button as HTMLButtonElement).disabled).length);
      expect(activeSendButtons).toBe(0);
    });
  }
});

test("demo surfaces explicit no-send safety language", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.locator("body")).toContainText(/no client message is sent|WABA outbound disabled/i);
});
