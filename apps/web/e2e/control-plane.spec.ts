import { expect, test } from "@playwright/test";

const routes = [
  { path: "/super-admin", heading: "KAIROS Super Admin" },
  { path: "/super-admin/organizations", heading: "Organizations" },
  { path: "/super-admin/subscriptions", heading: "Subscriptions" },
  { path: "/super-admin/usage", heading: "Platform Usage" },
  { path: "/branch-admin", heading: "Branch Admin" },
  { path: "/branch-admin/users", heading: "Branch Users" },
  { path: "/branch-admin/subscription", heading: "Branch Subscription" },
  { path: "/branch-admin/waba", heading: "Branch WABA Config" },
  { path: "/branch-admin/routing", heading: "Lead Routing" },
  { path: "/branch-admin/sessions", heading: "Branch Sessions" }
];

test.describe("commercial control plane routes", () => {
  for (const route of routes) {
    test(`${route.path} loads without unsafe controls`, async ({ page }) => {
      await page.goto(route.path);
      await expect(page.getByRole("heading", { name: new RegExp(route.heading, "i") }).first()).toBeVisible();

      const body = page.locator("body");
      await expect(body).not.toContainText(/Application error|Internal Server Error|This page could not be found/i);
      await expect(body).not.toContainText(/saved successfully|sent successfully|message sent|auto-send enabled/i);

      const activeSendButtons = await page
        .getByRole("button", { name: /^(send|auto-send|send message|kirim|connect whatsapp qr|scan qr)$/i })
        .evaluateAll((buttons) => buttons.filter((button) => !(button as HTMLButtonElement).disabled).length);
      expect(activeSendButtons).toBe(0);
    });
  }
});

test("control plane surfaces receive-only safety language", async ({ page }) => {
  await page.goto("/branch-admin/waba");
  await expect(page.locator("body")).toContainText(/receive-only|outbound remains disabled|No personal WhatsApp QR/i);
});
