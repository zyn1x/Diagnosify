import { render, screen, cleanup } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it } from "vitest";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { Landing } from "./App";
import { Auth } from "./Account";
afterEach(cleanup);
it("offers registration", () => {
  render(
    <MemoryRouter>
      <Landing />
    </MemoryRouter>,
  );
  expect(
    screen.getByRole("link", { name: /Create account/ }).getAttribute("href"),
  ).toBe("/auth/register");
});
it("validates login locally", async () => {
  render(
    <MemoryRouter initialEntries={["/auth/login"]}>
      <Routes>
        <Route path="/auth/:action" element={<Auth />} />
      </Routes>
    </MemoryRouter>,
  );
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect((await screen.findAllByRole("alert")).length).toBe(2);
});
