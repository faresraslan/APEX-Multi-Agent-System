import { render, screen, waitFor } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { expect } from "vitest";

import { routes } from "@/routes";

/** Render the full route tree at a given path using an in-memory router. */
export function renderApp(initialPath = "/") {
  const router = createMemoryRouter(routes, { initialEntries: [initialPath] });
  return { router, ...render(<RouterProvider router={router} />) };
}

/** Wait until header system info has loaded and no status check is pending. */
export async function waitForAppToSettle(): Promise<void> {
  await screen.findByText(/^v\d/);
  await waitFor(() => expect(screen.queryAllByRole("status")).toHaveLength(0));
}
