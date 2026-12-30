import { test, expect, Page } from "@playwright/test";
async function login(page: Page, role: string) {
  await page.goto("/");
  await page
    .getByLabel("University email")
    .fill(role.toLowerCase() + "@example.edu");
  await page.getByLabel("Password").fill(role + "-Test-42");
  await page.getByText("Sign in").click();
}
test("advisor denied on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await login(page, "Advisor");
  await expect(page.getByText("Access denied")).toBeVisible();
  await expect(page.getByRole("button", { name: "New event" })).toHaveCount(0);
});
test("marketing workflow survives refresh", async ({ page }) => {
  await login(page, "Marketing");
  const title = "Open day " + Date.now();
  await page.getByRole("button", { name: "New event" }).click();
  await page.getByText("Brief assistant").click();
  await page
    .getByLabel("Describe your event")
    .fill("Plan a webinar for Online MBA on Jan 14 with $4,000.");
  await page.getByText("Fill brief").click();
  await expect(page.locator('[name="budget"]')).toHaveValue("4000");
  await expect(page.locator('[name="program"]')).toHaveValue("Online MBA");
  await expect(page.locator('[name="date"]')).toHaveValue(/^\d{4}-01-14$/);
  for (const [k, v] of Object.entries({
    title,
    audience: "Students",
    date: "2099-01-14",
    time: "14:00",
    goal: "200",
  }))
    await page.locator('[name="' + k + '"]').fill(v);
  await page.getByText("Get recommendations").click();
  await page.getByLabel("Meta budget").fill("900");
  await page.getByText("Save plan", { exact: true }).click();
  page.on("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Approve plan" }).click();
  const launch = page.getByRole("button", { name: "Simulate launch" });
  await expect(launch).toBeDisabled();
  const approvals = page.getByRole("button", { name: "Approve asset" });
  await approvals.first().click();
  await expect(approvals).toHaveCount(5);
  await page.getByRole("button", { name: "Regenerate" }).first().click();
  await expect(approvals).toHaveCount(6);
  for (let i = 5; i >= 0; i--) {
    await approvals.first().click();
    await expect(approvals).toHaveCount(i);
  }
  await launch.click();
  await expect(page.getByText("Simulated launch complete")).toBeVisible();
  await page.reload();
  await page.getByText(title).click();
  await expect(page.getByText("Simulated launch complete")).toBeVisible();
  await expect(launch).toHaveCount(0);
});

for (const width of [375, 820, 1440]) {
  test("sample, assistant and keyboard at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 880 });
    await login(page, "Marketing");
    const fits = async () =>
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
    const newEvent = page.getByRole("button", { name: "New event" });
    await expect(newEvent).toBeEnabled();
    await newEvent.press("Enter");
    await fits();
    await page.getByText("Computer Science sample").click();
    await page.getByText("Get recommendations").click();
    await page.getByText("Ask about this plan").press("Enter");
    await page.getByText("Compare Meta vs LinkedIn at $500").click();
    await expect(page.getByRole("log")).toContainText("25.00");
    await page.getByLabel("Ask a question").fill("What about $600?");
    await page.getByLabel("Ask a question").press("Enter");
    await expect(page.getByRole("log")).toContainText("30.00");
    await fits();
    const slider = page.getByLabel("Meta slider");
    await slider.press("ArrowLeft");
    await expect(page.getByLabel("Meta budget")).toHaveValue("1249");
    await page.getByRole("button", { name: "Save plan" }).click();
    page.once("dialog", (d) => d.dismiss());
    const approve = page.getByRole("button", { name: "Approve plan" });
    await approve.click();
    await expect(approve).toBeVisible();
    page.once("dialog", (d) => d.accept());
    await approve.click();
    await expect(
      page.getByRole("heading", { name: /Review assets/ }),
    ).toBeVisible();
    await fits();
    const field = page.getByLabel(/Headline/).first();
    await field.fill("Guaranteed admission");
    await page.getByText("Save edit").click();
    await expect(page.getByRole("status")).toContainText("Remove guaranteed");
    await field.fill("Visit our campus");
    await page.getByText("Save edit").click();
    await expect(page.getByText("Version 2 / Manual")).toBeVisible();
    await page.getByText("Sign out").click();
    await expect(page.getByText("Sign in")).toBeVisible();
  });
}
