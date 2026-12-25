import { test, expect, type Page } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { execFileSync } from "node:child_process";
const mailbox = `from pathlib import Path
import sys,email,re
address=sys.argv[1]
for file in Path('/app/private/mail').glob('*.log'):
    message=email.message_from_bytes(file.read_bytes())
    if message['To']==address:
        print(re.search(r'code: ([0-9]+[.][a-z0-9-]+)',message.get_payload(decode=True).decode()).group(1))
        break`;
async function register(page: Page) {
  const address = "test-" + randomUUID() + "@example.invalid";
  const password = randomUUID();
  await page.goto("/auth/register");
  await page.getByLabel("Email address").fill(address);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByLabel("Email code")).toBeVisible();
  const code = execFileSync(
    "docker",
    ["compose", "exec", "-T", "backend", "python", "-c", mailbox, address],
    { encoding: "utf8" },
  ).trim();
  if (!code) throw Error("Missing local verification email");
  await page.getByLabel("Email code").fill(code);
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByLabel("Email address").fill(address);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("How are you feeling?")).toBeVisible();
  return { address, password };
}
async function erase(page: Page, password: string) {
  await page.goto("/privacy");
  await page.getByLabel("Confirm password").fill(password);
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByText("Delete permanently").click();
  await expect(page.getByText("Create account", { exact: true })).toBeVisible();
}
test("synthetic local journey", async ({ page, browser }) => {
  const screenshots = process.env.CAPTURE === "1";
  const capture = async (name: string) => {
    if (screenshots)
      await page.screenshot({
        path: "../docs/screenshots/" + name + ".png",
        fullPage: true,
      });
  };
  await page.goto("/");
  await expect(page.getByText("Research edition")).toBeVisible();
  await capture("landing");
  const { address, password } = await register(page);
  await page.goto("/profile");
  await page.getByLabel("Preferred name").fill("Alex");
  await page.getByLabel("Age", { exact: true }).fill("32");
  await page.getByText("Save changes").click();
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
  await page.goto("/privacy");
  await page.getByLabel("Allow local research assessments").check();
  await page.getByText("Save changes").click();
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
  await page.goto("/check");
  await page
    .getByRole("button", { name: "Chest discomfort", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("immediately");
  await page.getByRole("button", { name: "Remove Chest discomfort" }).click();
  await page.getByRole("button", { name: "Cough", exact: true }).click();
  await page.locator("input[name=temperature]").fill("37");
  await page.getByText("Save assessment").click();
  await expect(page.getByText("Save answer")).toBeVisible();
  const id = page.url().split("/").pop();
  for (let i = 0; i < 4; i++) {
    const answer = page.locator("input[name=answer]");
    await answer.fill("unknown");
    await page.getByText("Save answer").click();
    if (i < 3) await expect(answer).toHaveValue("");
  }
  await expect(
    page.getByText("insufficient information", { exact: true }),
  ).toBeVisible();
  await page.goto("/assessments");
  await expect(
    page.locator('main a[href="/results/' + id + '"]'),
  ).toBeVisible();
  await page.goto("/check");
  await expect(page.getByText(/110 modeled symptom/)).toBeVisible();
  await expect(page.getByText(/113 fields/)).toBeVisible();
  for (const label of ["Cough", "Fever", "Chills", "Sore throat", "Diabetes"]) {
    await page.getByRole("button", { name: label, exact: true }).click();
  }
  await page.locator("input[name=oxygen]").fill("97");
  await page.locator("input[name=systolic]").fill("120");
  await page.locator("input[name=diastolic]").fill("80");
  await page.locator("input[name=heart_rate]").fill("78");
  if (process.env.WITH_NHAMCS === "1")
    await page.getByLabel("Compare with the NHAMCS research model").check();
  await page.getByText("Save assessment").click();
  if (process.env.WITH_PARTIAL_MODEL === "1") {
    await expect(page.getByText("Ranked research estimates")).toBeVisible();
    const links = page.locator("article a.line");
    await expect(links).toHaveCount(47);
    await page.reload();
    await expect(links).toHaveCount(47);
    if (process.env.WITH_NHAMCS === "1") {
      await expect(page.getByText(/4 measurements/)).toBeVisible();
      await expect(
        page.getByText("Respiratory system", { exact: true }),
      ).toBeVisible();
      await expect(
        page.getByText("Other primary codes", { exact: true }),
      ).toBeVisible();
    }
    await page.getByLabel("Search all 47 conditions").fill("Influenza");
    await links.first().click();
    await expect(
      page.getByRole("heading", { name: "Influenza" }),
    ).toBeVisible();
    await expect(page.getByText(/Prescription antivirals/)).toBeVisible();
    await page.getByText(/Indian pharmacy directory →/).click();
    await expect(page.getByRole("link", { name: /Tata 1mg/ })).toHaveAttribute(
      "href",
      "https://www.1mg.com/",
    );
  } else
    await expect(
      page.getByText(/model is unavailable|Ranked research estimates/),
    ).toBeVisible();
  await page.goto("/replay");
  await page.getByText("Run synthetic case").click();
  if (process.env.WITH_MODEL === "1") {
    await page.getByRole("link", { name: /Unstable angina/ }).click();
    await expect(page.getByText(/I20.0/)).toBeVisible();
  } else
    await expect(
      page.getByText(/replay unavailable|Ranked synthetic candidates/),
    ).toBeVisible();
  await page.goto("/reports");
  const data = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 1100;
    canvas.height = 240;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, 1100, 240);
    ctx.fillStyle = "black";
    ctx.font = "52px Arial";
    ctx.fillText("Glucose 96 mg/dL", 60, 120);
    return canvas.toDataURL().split(",")[1];
  });
  await page.getByLabel("Report file").setInputFiles({
    name: "synthetic.png",
    mimeType: "image/png",
    buffer: Buffer.from(data, "base64"),
  });
  await page.getByText("Upload report", { exact: true }).click();
  await expect(page.getByRole("checkbox")).toBeVisible({ timeout: 45000 });
  const report = page.url().split("/").pop();
  await page.getByRole("checkbox").check();
  await page.getByText("Confirm selected values").click();
  await expect(page.getByText(/Patient confirmed/)).toBeVisible();
  await page.goto("/dashboard");
  await expect(page.getByText("Welcome, Alex")).toBeVisible();
  await capture("dashboard");
  for (const width of [1360, 390]) {
    await page.setViewportSize({ width, height: 860 });
    for (const route of [
      "dashboard",
      "analytics",
      "medicines",
      "assistant",
      "history",
      "check",
      "reports",
      "diseases",
      "profile",
      "privacy",
    ]) {
      await page.goto("/" + route);
      await expect(page.locator("main h1")).toBeVisible();
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
      if (width === 390 && route === "dashboard") await capture("mobile");
    }
  }
  const other = await browser.newPage({ baseURL: "http://127.0.0.1:5173" });
  const second = await register(other);
  for (const url of [
    "assessments/" + id + "/",
    "reports/" + report + "/download/",
  ]) {
    const result = await other.request.get("/api/v1/" + url);
    expect(result.status()).toBe(404);
  }
  await erase(other, second.password);
  await other.close();
  await page.getByText("Sign out").click();
  await expect(page.getByText("Research edition")).toBeVisible();
  expect((await page.request.get("/api/v1/profile/")).status()).toBe(403);
  // First account is disposable. Clean it through the same login UI.
  await page.goto("/auth/login");
  await page.getByLabel("Email address").fill(address);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("How are you feeling?")).toBeVisible();
  await erase(page, password);
});

test.describe("Live Gemini", () => {
  test.skip(process.env.LIVE_GEMINI !== "1", "External API opt-in required");
  for (const feature of ["symptom checker", "information assistant"]) {
    test(feature, async ({ page }) => {
      const { password } = await register(page);
      try {
        await page.goto("/privacy");
        await page.getByLabel("Allow local research assessments").check();
        await page.getByLabel(/Send text I explicitly/).check();
        await page.getByText("Save changes").click();
        await expect(page.getByText("Saved", { exact: true })).toBeVisible();
        if (feature === "information assistant") {
          await page.goto("/assistant");
          await page
            .getByLabel("Educational question")
            .fill("What is a biopsy?");
          const response = page.waitForResponse("**/api/v1/assistant/", {
            timeout: 32000,
          });
          await page.getByText("Find a passage").click();
          const result = await response;
          expect(result.status()).toBe(200);
          const body = await result.json();
          expect(body.answer).toMatch(/pathologist/i);
          await expect(page.locator("article p")).toHaveText(body.answer);
          await expect(
            page.getByRole("link", { name: /National Cancer Institute/ }),
          ).toHaveAttribute(
            "href",
            "https://www.cancer.gov/publications/dictionaries/cancer-terms/def/biopsy",
          );
          return;
        }
        await page.goto("/profile");
        await page.getByLabel("Age", { exact: true }).fill("32");
        await page.getByText("Save changes").click();
        await expect(page.getByText("Saved", { exact: true })).toBeVisible();
        await page.goto("/check");
        await page.getByText("Describe symptoms with Gemini").click();
        await page
          .getByRole("textbox")
          .fill(
            "Synthetic example: I have a cough and a headache. I do not have a fever.",
          );
        const extraction = page.waitForResponse("**/api/v1/extract/", {
          timeout: 32000,
        });
        await page.getByText("Extract suggestions").click();
        const response = await extraction;
        expect(response.status()).toBe(200);
        expect((await response.json()).proposals).toEqual([
          "cough",
          "headache",
        ]);
        await expect(page.getByText("Save assessment")).toBeDisabled();
        await page.getByText("Confirm listed symptoms").click();
        await page.getByText("Save assessment").click();
        await expect(page.getByText("Save answer")).toBeVisible();
        const id = page.url().split("/").pop();
        const record = await page.request.get(
          "/api/v1/assessments/" + id + "/",
        );
        expect(record.status()).toBe(200);
        const findings = (await record.json()).findings as {
          symptom: string;
          state: string;
        }[];
        expect(
          findings
            .filter((f) => f.state === "present")
            .map((f) => f.symptom)
            .sort(),
        ).toEqual(["cough", "headache"]);
        expect(findings.some((f) => f.symptom === "fever")).toBe(false);
        for (let i = 0; i < 4; i++) {
          const answer = page.locator("input[name=answer]");
          await answer.fill("unknown");
          await page.getByText("Save answer").click();
          if (i < 3) await expect(answer).toHaveValue("");
        }
        await expect(
          page.getByText("insufficient information", { exact: true }),
        ).toBeVisible();
      } finally {
        await erase(page, password);
      }
    });
  }
});
