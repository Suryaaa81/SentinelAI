const { chromium } = require(process.env.SENTINEL_PLAYWRIGHT || "playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

async function smoke() {
  const browser = await chromium.launch({
    executablePath: process.env.SENTINEL_BROWSER || undefined,
    headless: true
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const base = process.env.SENTINEL_URL || "http://127.0.0.1:8080";
    await page.goto(base);
    await page.getByRole("heading", { name: "Overview", exact: true }).waitFor();
    await page.getByRole("link", { name: "Settings", exact: true }).click();
    await page.getByLabel("Operator token").fill(process.env.SENTINEL_TOKEN);
    await page.getByRole("button", { name: "Save for this tab" }).click();
    await page.getByRole("link", { name: "Simulation lab" }).click();
    await page.getByRole("button", { name: "Run simulation" }).click();
    await page.getByText(/^20 events recorded/).waitFor();
    await page.getByLabel("Scenario").selectOption("db-pool");
    await page.getByRole("button", { name: "Run simulation" }).click();
    await page.getByText("events recorded. ", { exact: false }).waitFor();
    await page.getByRole("link", { name: "Open incident history" }).click();
    await page.getByLabel("Search incidents").fill("inventory");
    await page.getByRole("link", { name: /^#\d+$/ }).first().click();
    await page.getByText("Connection pool exhaustion", { exact: true }).waitFor();
    if (process.env.SENTINEL_SCREENSHOTS) {
      await page.screenshot({ path: path.join(process.env.SENTINEL_SCREENSHOTS, "incident.png"), fullPage: true });
    }
    await page.getByRole("button", { name: "Resolve incident" }).click();
    await page.getByRole("button", { name: "Reopen incident" }).waitFor();
    await page.getByRole("link", { name: "Overview" }).click();
    await page.getByRole("img", { name: /Latency trend/ }).waitFor();
    if (process.env.SENTINEL_SCREENSHOTS) {
      await page.screenshot({ path: path.join(process.env.SENTINEL_SCREENSHOTS, "overview.png"), fullPage: true });
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByRole("link", { name: "Evaluation lab" }).click();
    await page.getByRole("heading", { name: "Detection comparison" }).waitFor();
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.getByRole("link", { name: "Simulation lab" }).click();
    await page.getByLabel("Scenario").selectOption("config");
    await page.getByRole("button", { name: "Run simulation" }).click();
    await page.getByText(/^20 events recorded/).waitFor();
    await page.getByRole("link", { name: "Open incident history" }).click();
    await page.getByLabel("Search incidents").fill("payment");
    await page.getByRole("link", { name: /^#\d+$/ }).first().click();
    await page.getByRole("heading", { name: "Fix validation" }).waitFor();
    await page.getByText(/Restore the demo fixture/).waitFor();
    await page.getByRole("link", { name: "Simulation lab" }).click();
    await page.getByRole("button", { name: "Reset demo telemetry" }).click();
    await page.getByText("Synthetic telemetry cleared.").waitFor();
    assert.deepEqual(errors, []);
    console.log("Browser workflow passed at desktop and mobile widths");
  } finally {
    await browser.close();
  }
}
smoke().catch(error => { console.error(error); process.exitCode = 1; });
