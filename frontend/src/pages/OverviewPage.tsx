import { Card, Icon, PageHeader, StatusBadge, type IconName } from "@/components/ui";
import { SystemStatusPanel } from "@/features/system-status";

interface ModulePlaceholder {
  name: string;
  icon: IconName;
  description: string;
}

/** Future modules. Shown as placeholders only: no counts or activity are displayed. */
const MODULES: readonly ModulePlaceholder[] = [
  { name: "Projects", icon: "projects", description: "Generated software projects" },
  { name: "Agents", icon: "agents", description: "Specialized AI agents" },
  { name: "Tasks", icon: "tasks", description: "Planned and executed work" },
  { name: "Approvals", icon: "approvals", description: "Human approval queue" },
];

export function OverviewPage() {
  return (
    <>
      <PageHeader
        title="APEX"
        description="Multi-Agent AI Software Development System — a platform where specialized AI agents turn natural-language requirements into complete software projects."
      />

      <div
        role="note"
        className="mb-8 flex items-start gap-3 rounded-xl border border-brand-100 bg-gradient-to-r from-brand-50 to-cyan-50 p-4"
      >
        <Icon name="info" className="mt-0.5 h-5 w-5 shrink-0 text-brand-600" />
        <div className="text-sm">
          <p className="font-semibold text-slate-900">Initial foundation stage</p>
          <p className="mt-0.5 text-slate-600">
            Infrastructure, health monitoring, and the dashboard shell are in place. Agents,
            orchestration, LLM providers, and project management are not implemented yet.
          </p>
        </div>
      </div>

      <SystemStatusPanel />

      <section aria-labelledby="modules-heading" className="mt-8">
        <h2
          id="modules-heading"
          className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500"
        >
          Platform modules
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {MODULES.map((module) => (
            <Card key={module.name} className="border-dashed" data-testid={`module-${module.name.toLowerCase()}`}>
              <div className="flex items-center justify-between">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-500">
                  <Icon name={module.icon} />
                </span>
                <StatusBadge tone="neutral" label="Not implemented" />
              </div>
              <h3 className="mt-4 text-sm font-semibold text-slate-900">{module.name}</h3>
              <p className="mt-1 text-xs text-slate-500">{module.description}</p>
              <p className="mt-3 text-xs text-slate-400">Planned for a future implementation task.</p>
            </Card>
          ))}
        </div>
      </section>
    </>
  );
}
