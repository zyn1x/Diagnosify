import { afterAll, afterEach, beforeAll, it, expect, vi } from "vitest";
import { cleanup, screen, render, fireEvent } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import userEvent from "@testing-library/user-event";
import { cache } from "./api";
import { Check, Results, Proposals, Replay } from "./Assessment";
import { Review, Reports } from "./Reports";
import type { ReactNode } from "react";
const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterAll(() => server.close());
afterEach(() => {
  cleanup();
  cache.clear();
  server.resetHandlers();
});
const url = (path: string) => "*/api/v1/" + path;
function show(component: ReactNode) {
  render(
    <QueryClientProvider client={cache}>
      <MemoryRouter initialEntries={["/1"]}>
        <Routes>
          <Route path="/:id" element={component} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
it("blocks emergency progression", async () => {
  server.use(
    http.get(url("symptoms/"), () =>
      HttpResponse.json({
        results: [
          { code: "chest-discomfort", name: "Chest discomfort", alert: true },
        ],
      }),
    ),
    http.get(url("consent/"), () => HttpResponse.json({ research: true })),
  );
  show(<Check />);
  await userEvent.click(await screen.findByText("Chest discomfort"));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText("Continue")).toBeNull();
});
it("requires explicit proposal confirmation", async () => {
  server.use(
    http.post(url("extract/"), () =>
      HttpResponse.json({ proposals: ["cough"] }),
    ),
  );
  const confirm = vi.fn();
  show(<Proposals confirm={confirm} />);
  await userEvent.click(screen.getByText(/Describe symptoms/));
  await userEvent.type(screen.getByRole("textbox"), "fixture");
  await userEvent.click(screen.getByText("Extract suggestions"));
  const button = await screen.findByText("Confirm listed symptoms");
  expect(confirm).not.toHaveBeenCalled();
  await userEvent.click(button);
  expect(confirm).toHaveBeenCalledWith(["cough"]);
});
it("shows model unavailability without estimates", async () => {
  server.use(
    http.post(url("replay/"), () =>
      HttpResponse.json({ error: "Offline" }, { status: 503 }),
    ),
  );
  server.use(get("predictions/", empty));
  show(<Replay />);
  await userEvent.click(screen.getByText("Run synthetic case"));
  expect((await screen.findByRole("alert")).textContent).toBe("Offline");
});
it("renders a followup and missing estimates", async () => {
  server.use(
    http.get(url("assessments/1/"), () =>
      HttpResponse.json({
        id: 1,
        status: "questionnaire",
        findings: [],
        vitals: [],
      }),
    ),
    http.get(url("assessments/1/followup/"), () =>
      HttpResponse.json({
        question: { id: 1, prompt: "Test question" },
        remaining: 2,
      }),
    ),
  );
  show(<Results />);
  expect(await screen.findByLabelText("Test question")).toBeTruthy();
  expect(screen.getByText(/No disease estimate/)).toBeTruthy();
});
it("shows empty reports", async () => {
  server.use(
    http.get(url("reports/"), () =>
      HttpResponse.json({ count: 0, results: [] }),
    ),
  );
  show(<Reports />);
  expect(await screen.findByText(/No reports yet/)).toBeTruthy();
});
it("submits only selected labs", async () => {
  const submitted = vi.fn();
  server.use(
    http.get(url("reports/1/"), () =>
      HttpResponse.json({
        id: 1,
        status: "review",
        labs: [
          { id: 2, page: 1, original: "fixture" },
          { id: 3, page: 2, original: "other" },
        ],
      }),
    ),
    http.post(url("reports/1/verify/"), async ({ request }) => {
      submitted(await request.json());
      return HttpResponse.json({ status: "verified" });
    }),
  );
  show(<Review />);
  await userEvent.click(await screen.findByLabelText(/fixture/));
  await userEvent.click(screen.getByText("Confirm selected values"));
  await vi.waitFor(() => expect(submitted).toHaveBeenCalledWith({ ids: [2] }));
});
import { Settings } from "./Account";
import { App } from "./App";
import { Records, Analytics } from "./Records";
import { Medicines, Diseases } from "./Library";
import { Assistant } from "./Assistant";

const get = (path: string, value: Record<string, unknown>) =>
  http.get(url(path), () => HttpResponse.json(value));
const empty = { count: 0, results: [], next: null };
const profile = { age: 32, sex: "U", name: "Alex" };
it("redirects private routes and validates a rejected login", async () => {
  history.replaceState({}, "", "/dashboard");
  server.use(
    get("session/", { email: null }),
    http.post(url("auth/login/"), () =>
      HttpResponse.json({ error: "Denied" }, { status: 400 }),
    ),
  );
  render(<App />);
  await userEvent.type(
    await screen.findByLabelText("Email address"),
    "test@example.org",
  );
  await userEvent.type(screen.getByLabelText("Password"), "fixture-password");
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByText("Denied")).toBeTruthy();
});
it("shows a signed in dashboard with patient measurements", async () => {
  history.replaceState({}, "", "/dashboard");
  server.use(
    get("session/", { email: "fixture@example.org" }),
    get("profile/", profile),
    get("assessments/", {
      count: 1,
      results: [
        { id: 1, created: "2024-01-01", status: "insufficient_information" },
      ],
    }),
    get("vitals/", {
      count: 1,
      results: [{ kind: "temperature", value: 37, unit: "°C", id: 1 }],
    }),
  );
  render(<App />);
  expect(await screen.findByText("Welcome, Alex")).toBeTruthy();
  expect(screen.getByText(/37 °C/)).toBeTruthy();
  await userEvent.click(screen.getByLabelText("Switch theme"));
  expect(document.querySelector(".dark")).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Navigation" }));
  expect(document.querySelector("nav.open")).toBeTruthy();
});
it("updates a profile with no weight", async () => {
  const patch = vi.fn();
  server.use(
    get("profile/", profile),
    get("consent/", {}),
    http.patch(url("profile/"), async ({ request }) => {
      patch(await request.json());
      return HttpResponse.json(profile);
    }),
  );
  show(<Settings />);
  await userEvent.clear(await screen.findByLabelText("Preferred name"));
  await userEvent.click(screen.getByText("Save changes"));
  await screen.findByText("Saved");
  expect(patch).toHaveBeenCalledWith(
    expect.objectContaining({ name: "", weight_kg: null }),
  );
});
it("sends explicit consent choices", async () => {
  const submit = vi.fn();
  server.use(
    get("profile/", profile),
    get("consent/", {}),
    http.post(url("consent/"), async ({ request }) => {
      submit(await request.json());
      return HttpResponse.json({});
    }),
  );
  show(<Settings privacy />);
  await userEvent.click(await screen.findByLabelText(/Allow local/));
  await userEvent.click(screen.getByText("Save changes"));
  await screen.findByText("Saved");
  expect(submit).toHaveBeenCalledWith({ research: true, external_ai: false });
});
it("keeps a failed report upload recoverable", async () => {
  server.use(
    get("reports/", empty),
    http.post(url("reports/"), () =>
      HttpResponse.json({ error: "Invalid report" }, { status: 400 }),
    ),
  );
  show(<Reports />);
  await userEvent.upload(
    screen.getByLabelText("Report file"),
    new File(["x"], "test.pdf", { type: "application/pdf" }),
  );
  fireEvent.submit(screen.getByText("Upload report").closest("form")!);
  expect(await screen.findByText("Invalid report")).toBeTruthy();
});
it("sends confirmed symptom states and a measurement", async () => {
  const submit = vi.fn();
  server.use(
    get("consent/", { research: true }),
    get("symptoms/", { results: [{ name: "Cough", code: "cough" }] }),
    http.post(url("assessments/"), async ({ request }) => {
      submit(await request.json());
      return HttpResponse.json({ error: "fixture rejection" }, { status: 400 });
    }),
  );
  show(<Check />);
  await screen.findByLabelText("Search symptoms");
  await userEvent.type(screen.getByLabelText("Search symptoms"), "cou");
  await userEvent.click(screen.getByText("Cough"));
  await userEvent.click(screen.getByText("Additional details"));
  await userEvent.type(screen.getByLabelText("severity"), "mild");
  await userEvent.type(screen.getByLabelText("temperature"), "37");
  await userEvent.click(screen.getByText("Save assessment"));
  await screen.findByText("fixture rejection");
  expect(submit.mock.calls[0][0].vitals[0].value).toBe(37);
  expect(submit.mock.calls[0][0].findings[0].severity).toBe("mild");
});
it("distinguishes synthetic scores", async () => {
  server.use(
    http.post(url("replay/"), () =>
      HttpResponse.json({
        status: "synthetic_replay",
        version: "fixture",
        uncertainty: 0.2,
        candidates: [{ condition: "A", score: 0.8 }],
      }),
    ),
  );
  server.use(get("predictions/", empty));
  show(<Replay />);
  await userEvent.click(screen.getByText("Run synthetic case"));
  expect(await screen.findByText(/Ranked synthetic/)).toBeTruthy();
  expect(screen.getByText(/Uncertainty/)).toBeTruthy();
});
it("shows assistant attribution", async () => {
  server.use(
    http.post(url("assistant/"), () =>
      HttpResponse.json({
        answer: "passage",
        title: "Fixture",
        citation: "https://example.org",
      }),
    ),
  );
  show(<Assistant />);
  await userEvent.type(
    screen.getByLabelText("Educational question"),
    "test question",
  );
  await userEvent.click(screen.getByText("Find a passage"));
  expect((await screen.findByRole("link")).getAttribute("href")).toBe(
    "https://example.org",
  );
});
it("separates pharmacy information and missing medicines", async () => {
  server.use(
    get("medicines/", empty),
    get("pharmacies/", {
      results: [{ name: "Fixture", url: "https://example.org" }],
    }),
  );
  show(<Medicines />);
  expect(await screen.findByText(/No reviewed/)).toBeTruthy();
  expect(await screen.findByRole("link")).toBeTruthy();
});
it("opens indexed disease details", async () => {
  server.use(
    get("diseases/", {
      results: [
        {
          name: "Fixture",
          id: 1,
          code: "TEST",
          reference: "https://example.org",
        },
      ],
    }),
    get("diseases/1/references/", { links: ["https://example.org"] }),
  );
  show(<Diseases />);
  await userEvent.click(await screen.findByText(/Fixture/));
  expect(await screen.findByText(/ICD-10/)).toBeTruthy();
});
it("adds a self-reported medication", async () => {
  const add = vi.fn();
  server.use(
    get("history/", empty),
    get("medications/", empty),
    http.post(url("medications/"), async ({ request }) => {
      add(await request.json());
      return HttpResponse.json({});
    }),
  );
  show(<Records />);
  await userEvent.click(screen.getByText("medications"));
  await userEvent.type(screen.getByLabelText("Name"), "fixture");
  await userEvent.click(screen.getByText("Add record"));
  await vi.waitFor(() =>
    expect(add).toHaveBeenCalledWith(
      expect.objectContaining({ name: "fixture", current: "true" }),
    ),
  );
});
it("checks for blank measurements before submission", async () => {
  server.use(
    get("vitals/", empty),
    http.post(url("measurements/"), () => HttpResponse.json([])),
  );
  show(<Analytics />);
  await userEvent.click(screen.getByText("Save measurements"));
  await screen.findByRole("alert");
  await userEvent.type(screen.getByLabelText("temperature"), "37");
  await userEvent.click(screen.getByText("Save measurements"));
  expect(await screen.findByText("Measurements saved")).toBeTruthy();
});
it("exposes only confirmed results for export", async () => {
  server.use(
    get("reports/1/", {
      id: 1,
      status: "verified",
      labs: [
        { id: 1, confirmed: true, original: "reviewed" },
        { id: 2, confirmed: false, original: "unchecked" },
      ],
    }),
  );
  show(<Review />);
  const href =
    (await screen.findByText("Export confirmed results")).getAttribute(
      "href",
    ) || "";
  expect(href).toContain("reviewed");
  expect(href).not.toContain("unchecked");
});
it("shows past synthetic cases separately", async () => {
  server.use(
    get("predictions/", {
      count: 1,
      results: [
        {
          id: 1,
          case: 0,
          result: {
            version: "version1",
            candidates: [{ condition: "TestLabel" }],
          },
        },
      ],
    }),
  );
  show(<Replay />);
  await userEvent.click(await screen.findByText("Recent synthetic replays"));
  expect(screen.getByText(/TestLabel/)).toBeTruthy();
});
it("displays a paginated report history", async () => {
  server.use(
    http.get(url("reports/"), ({ request }) =>
      HttpResponse.json(
        new URL(request.url).searchParams.get("page") === "2"
          ? {
              count: 2,
              results: [{ id: 2, status: "failed", created: "2024-01-01" }],
            }
          : {
              count: 2,
              results: [{ id: 1, status: "review", created: "2024-01-01" }],
              next: "2",
            },
      ),
    ),
  );
  show(<Reports />);
  await userEvent.click(await screen.findByText("Next"));
  expect(await screen.findByText("failed")).toBeTruthy();
  await userEvent.click(screen.getByText("Previous"));
  expect(await screen.findByText("review")).toBeTruthy();
});
it("shows a saved answer on a completed assessment", async () => {
  server.use(
    get("assessments/1/", {
      id: 1,
      status: "insufficient_information",
      findings: [{ symptom: "cough", state: "unknown" }],
      vitals: [{ id: 1, kind: "temperature", value: 37, unit: "°C" }],
      answers: [{ prompt: "Onset", text: "fixture" }],
    }),
  );
  show(<Results />);
  expect(await screen.findByText(/Onset/)).toBeTruthy();
  expect(screen.getByText("unknown")).toBeTruthy();
  expect(screen.getByText(/37 °C/)).toBeTruthy();
});
it("filters saved estimates without reranking or losing small scores", async () => {
  server.use(
    get("assessments/1/", {
      id: 1,
      status: "ranked",
      findings: [],
      vitals: [],
      answers: [],
      research: {
        version: "fixture1",
        feature_count: 4,
        candidates: [
          { condition: "Alpha", score: 0.99999 },
          { condition: "Beta", score: 0.00001 },
        ],
      },
    }),
  );
  show(<Results />);
  const search = await screen.findByRole("searchbox");
  expect(screen.getByText("<0.01%")).toBeTruthy();
  await userEvent.type(search, "BET");
  expect(screen.queryByRole("link", { name: /Alpha/ })).toBeNull();
  expect(screen.getByRole("link", { name: /Beta/ })).toBeTruthy();
  await userEvent.type(search, "z");
  expect(screen.getByText(/No matching condition/)).toBeTruthy();
});
it("keeps the ED comparison separate from DDXPlus", async () => {
  server.use(
    get("assessments/1/", {
      id: 1,
      status: "low_confidence",
      findings: [{ symptom: "cough", name: "Cough", state: "present" }],
      vitals: [],
      research: {
        nhamcs: {
          status: "available",
          symptoms: ["cough"],
          history: [],
          vitals: ["temperature", "oxygen"],
          version: "fixture",
          groups: [{ name: "Test code group", score: 0.75 }],
        },
      },
    }),
  );
  show(<Results />);
  expect(await screen.findByText("Test code group")).toBeTruthy();
  expect(screen.getByText("75.0%")).toBeTruthy();
  expect(screen.getByText(/No disease estimate/)).toBeTruthy();
});
