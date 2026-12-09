import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "@/services/apiClient";
import { healthService } from "@/services/healthService";
import { apiOk, dbDown, dbOk, redisDown, redisOk } from "@/test/fixtures";

import { SystemStatusPanel } from "./SystemStatusPanel";

const card = (name: string) => screen.getByTestId(`service-status-${name}`);

describe("SystemStatusPanel", () => {
  it("shows a loading state while checks are pending", () => {
    const pending = () => new Promise<never>(() => {});
    vi.spyOn(healthService, "getApiHealth").mockImplementation(pending);
    vi.spyOn(healthService, "getDatabaseHealth").mockImplementation(pending);
    vi.spyOn(healthService, "getRedisHealth").mockImplementation(pending);

    render(<SystemStatusPanel />);

    for (const name of ["backend", "database", "redis"]) {
      expect(within(card(name)).getByRole("status")).toBeInTheDocument();
      expect(within(card(name)).getByText("Contacting service…")).toBeInTheDocument();
    }
  });

  it("shows operational state and latency when all services respond ok", async () => {
    vi.spyOn(healthService, "getApiHealth").mockResolvedValue(apiOk);
    vi.spyOn(healthService, "getDatabaseHealth").mockResolvedValue(dbOk);
    vi.spyOn(healthService, "getRedisHealth").mockResolvedValue(redisOk);

    render(<SystemStatusPanel />);

    await waitFor(() => expect(within(card("redis")).getByText("Operational")).toBeInTheDocument());
    expect(within(card("backend")).getByText("Operational")).toBeInTheDocument();
    expect(within(card("database")).getByText("Operational")).toBeInTheDocument();
    await waitFor(() => expect(screen.queryAllByRole("status")).toHaveLength(0));
    expect(within(card("database")).getByText("4.2 ms")).toBeInTheDocument();
  });

  it("shows the real unavailable state reported by the backend", async () => {
    vi.spyOn(healthService, "getApiHealth").mockResolvedValue(apiOk);
    vi.spyOn(healthService, "getDatabaseHealth").mockResolvedValue(dbDown);
    vi.spyOn(healthService, "getRedisHealth").mockResolvedValue(redisDown);

    render(<SystemStatusPanel />);

    await waitFor(() => expect(within(card("database")).getByText("Unavailable")).toBeInTheDocument());
    expect(within(card("database")).getByText(dbDown.detail!)).toBeInTheDocument();
    expect(within(card("redis")).getByText("Unavailable")).toBeInTheDocument();
    await waitFor(() => expect(within(card("backend")).getByText("Operational")).toBeInTheDocument());
  });

  it("shows unreachable / unknown states when the backend cannot be contacted", async () => {
    const offline = () => Promise.reject(new ApiError("Backend unreachable", { isNetworkError: true }));
    vi.spyOn(healthService, "getApiHealth").mockImplementation(offline);
    vi.spyOn(healthService, "getDatabaseHealth").mockImplementation(offline);
    vi.spyOn(healthService, "getRedisHealth").mockImplementation(offline);

    render(<SystemStatusPanel />);

    await waitFor(() => expect(within(card("backend")).getByText("Unreachable")).toBeInTheDocument());
    expect(within(card("backend")).getByText("Backend unreachable")).toBeInTheDocument();
    await waitFor(() => expect(within(card("database")).getByText("Unknown")).toBeInTheDocument());
    await waitFor(() => expect(within(card("redis")).getByText("Unknown")).toBeInTheDocument());
    // Never claims success when nothing responded.
    expect(screen.queryByText("Operational")).not.toBeInTheDocument();
  });

  it("re-runs all checks when Refresh is clicked", async () => {
    const api = vi.spyOn(healthService, "getApiHealth").mockResolvedValue(apiOk);
    const db = vi
      .spyOn(healthService, "getDatabaseHealth")
      .mockResolvedValueOnce(dbDown)
      .mockResolvedValue(dbOk);
    vi.spyOn(healthService, "getRedisHealth").mockResolvedValue(redisOk);

    render(<SystemStatusPanel />);
    await waitFor(() => expect(screen.queryAllByRole("status")).toHaveLength(0));
    expect(within(card("database")).getByText("Unavailable")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Refresh service status" }));

    await waitFor(() => expect(within(card("database")).getByText("Operational")).toBeInTheDocument());
    await waitFor(() => expect(screen.getByRole("button", { name: "Refresh service status" })).toBeEnabled());
    expect(api).toHaveBeenCalledTimes(2);
    expect(db).toHaveBeenCalledTimes(2);
  });
});
