import { Button, Icon } from "@/components/ui";
import { useAsyncResource } from "@/hooks/useAsyncResource";
import { healthService } from "@/services/healthService";

import { ServiceStatusCard } from "./ServiceStatusCard";
import { apiHealthView, dependencyHealthView } from "./serviceView";

/** How often live service checks are repeated while the page is open. */
export const STATUS_POLL_INTERVAL_MS = 30_000;

export function SystemStatusPanel() {
  const options = { pollIntervalMs: STATUS_POLL_INTERVAL_MS };
  const api = useAsyncResource(healthService.getApiHealth, options);
  const database = useAsyncResource(healthService.getDatabaseHealth, options);
  const redis = useAsyncResource(healthService.getRedisHealth, options);

  const refreshing = api.isRefreshing || database.isRefreshing || redis.isRefreshing;
  const refreshAll = () => {
    api.refresh();
    database.refresh();
    redis.refresh();
  };

  return (
    <section aria-labelledby="system-status-heading">
      <div className="mb-3 flex items-center justify-between">
        <h2 id="system-status-heading" className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          System status
        </h2>
        <Button onClick={refreshAll} disabled={refreshing} aria-label="Refresh service status">
          <Icon name="refresh" className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <ServiceStatusCard
          name="Backend"
          description="FastAPI application"
          icon="server"
          view={apiHealthView(api.state)}
        />
        <ServiceStatusCard
          name="Database"
          description="PostgreSQL"
          icon="database"
          view={dependencyHealthView(database.state)}
        />
        <ServiceStatusCard
          name="Redis"
          description="Cache & coordination"
          icon="bolt"
          view={dependencyHealthView(redis.state)}
        />
      </div>
    </section>
  );
}
