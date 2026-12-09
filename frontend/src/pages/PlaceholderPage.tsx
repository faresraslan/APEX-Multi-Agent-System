import { Card, Icon, PageHeader, StatusBadge } from "@/components/ui";
import type { NavItem } from "@/components/layout";

/** Honest placeholder for sections that exist in navigation but not yet in code. */
export function PlaceholderPage({ item }: { item: NavItem }) {
  return (
    <>
      <PageHeader title={item.label} description={item.description} />
      <Card className="flex flex-col items-center py-14 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-slate-100 text-slate-500">
          <Icon name={item.icon} className="h-6 w-6" />
        </span>
        <div className="mt-4">
          <StatusBadge tone="neutral" label="Not implemented" />
        </div>
        <p className="mt-3 max-w-md text-sm text-slate-500">
          The {item.label} module is a navigation placeholder in the foundation stage. It will be
          implemented in a future task.
        </p>
      </Card>
    </>
  );
}
