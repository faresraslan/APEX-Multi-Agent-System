import { Card, Icon, Spinner, StatusBadge, type IconName } from "@/components/ui";

import type { ServiceView } from "./serviceView";

interface ServiceStatusCardProps {
  name: string;
  description: string;
  icon: IconName;
  view: ServiceView;
}

export function ServiceStatusCard({ name, description, icon, view }: ServiceStatusCardProps) {
  return (
    <Card aria-label={`${name} status`} data-testid={`service-status-${name.toLowerCase()}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
            <Icon name={icon} />
          </span>
          <div>
            <h3 className="text-sm font-semibold text-slate-900">{name}</h3>
            <p className="text-xs text-slate-500">{description}</p>
          </div>
        </div>
        {view.isLoading ? (
          <Spinner label={`Checking ${name}`} />
        ) : (
          <StatusBadge tone={view.tone} label={view.label} pulse={view.tone === "success"} />
        )}
      </div>
      <div className="mt-4 min-h-5 text-xs">
        {view.detail ? (
          <p className="text-slate-600">{view.detail}</p>
        ) : view.latencyMs !== null ? (
          <p className="text-slate-500">
            Response time <span className="font-mono text-slate-700">{view.latencyMs} ms</span>
          </p>
        ) : view.isLoading ? (
          <p className="text-slate-400">Contacting service…</p>
        ) : (
          <p className="text-slate-500">Responding normally.</p>
        )}
      </div>
    </Card>
  );
}
