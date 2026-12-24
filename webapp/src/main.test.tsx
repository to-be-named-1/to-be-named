import { screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

beforeEach(() => {
  vi.resetModules();
  document.body.innerHTML = "";
});

test("mounts the application in #root", async () => {
  document.body.innerHTML = '<div id="root"></div>';
  await import("./main.tsx");
  expect(await screen.findByRole("heading", { level: 1 })).toBeDefined();
});

test("fails when the page has no #root", async () => {
  await expect(import("./main.tsx")).rejects.toThrow("#root");
});
