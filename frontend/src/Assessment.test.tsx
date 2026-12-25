import { render, screen } from "@testing-library/react";
import { it, expect, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import { Selection, measurements } from "./Assessment";
it("selects a catalogue identifier", async () => {
  const change = vi.fn();
  render(
    <Selection
      items={[{ name: "Cough", code: "cough" }]}
      selected={[]}
      change={change}
    />,
  );
  await userEvent.click(screen.getByText("Cough"));
  expect(change).toHaveBeenCalledWith([{ symptom: "cough", state: "present" }]);
});
it("omits blank values", () => {
  const form = new FormData();
  form.set("oxygen", "");
  form.set("temperature", "37");
  form.set("temperatureUnit", "°C");
  expect(measurements(form)).toEqual([
    { kind: "temperature", value: 37, unit: "°C" },
  ]);
});
