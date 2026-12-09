import { screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { NAV_ITEMS } from "@/components/layout";
import { healthService } from "@/services/healthService";
import { apiOk, dbOk, redisOk, systemInfo } from "@/test/fixtures";
import { renderApp, waitForAppToSettle } from "@/test/renderApp";

describe("App", () => {
  beforeEach(() => {
    vi.spyOn(healthService, "getApiHealth").mockResolvedValue(apiOk);
    vi.spyOn(healthService, "getDatabaseHealth").mockResolvedValue(dbOk);
    vi.spyOn(healthService, "getRedisHealth").mockResolvedValue(redisOk);
    vi.spyOn(healthService, "getSystemInfo").mockResolvedValue(systemInfo);
  });

  it("renders the application shell with all sidebar items", async () => {
    renderApp("/");
    const nav = screen.getByRole("complementary", { name: "Primary" });
    for (const item of NAV_ITEMS) {
      expect(within(nav).getByRole("link", { name: new RegExp(item.label) })).toBeInTheDocument();
    }
    await waitForAppToSettle();
  });

  it("loads the Overview dashboard", async () => {
    renderApp("/");
    expect(screen.getByRole("heading", { level: 1, name: "APEX" })).toBeInTheDocument();
    expect(screen.getByText(/Multi-Agent AI Software Development System/)).toBeInTheDocument();
    expect(screen.getByText("Initial foundation stage")).toBeInTheDocument();
    for (const module of ["projects", "agents", "tasks", "approvals"]) {
      expect(screen.getByTestId(`module-${module}`)).toHaveTextContent("Not implemented");
    }
    // System info from the backend is shown in the header once loaded.
    expect(await screen.findByText("v0.1.0")).toBeInTheDocument();
    await waitForAppToSettle();
  });
});
