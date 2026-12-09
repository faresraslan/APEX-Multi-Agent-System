import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { healthService } from "@/services/healthService";
import { apiOk, dbOk, redisOk, systemInfo } from "@/test/fixtures";
import { renderApp, waitForAppToSettle } from "@/test/renderApp";

describe("navigation", () => {
  beforeEach(() => {
    vi.spyOn(healthService, "getApiHealth").mockResolvedValue(apiOk);
    vi.spyOn(healthService, "getDatabaseHealth").mockResolvedValue(dbOk);
    vi.spyOn(healthService, "getRedisHealth").mockResolvedValue(redisOk);
    vi.spyOn(healthService, "getSystemInfo").mockResolvedValue(systemInfo);
  });

  const sidebar = () => screen.getByRole("complementary", { name: "Primary" });

  it("navigates to a placeholder section and back to Overview", async () => {
    const user = userEvent.setup();
    const { router } = renderApp("/");
    await waitForAppToSettle();

    await user.click(within(sidebar()).getByRole("link", { name: /Projects/ }));
    expect(router.state.location.pathname).toBe("/projects");
    expect(screen.getByRole("heading", { level: 1, name: "Projects" })).toBeInTheDocument();
    expect(screen.getByText(/navigation placeholder in the foundation stage/)).toBeInTheDocument();

    await user.click(within(sidebar()).getByRole("link", { name: /Overview/ }));
    expect(router.state.location.pathname).toBe("/");
    expect(screen.getByRole("heading", { level: 1, name: "APEX" })).toBeInTheDocument();
  });

  it("marks the active sidebar link", async () => {
    const user = userEvent.setup();
    renderApp("/");
    await waitForAppToSettle();
    const approvals = within(sidebar()).getByRole("link", { name: /Approvals/ });
    await user.click(approvals);
    expect(approvals).toHaveAttribute("aria-current", "page");
  });

  it("shows a not-found page for unknown routes", async () => {
    renderApp("/does-not-exist");
    expect(screen.getByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    await waitForAppToSettle();
  });
});
