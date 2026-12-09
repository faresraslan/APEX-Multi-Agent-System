import { Icon, StatusBadge } from "@/components/ui";
import { useAsyncResource } from "@/hooks/useAsyncResource";
import { healthService } from "@/services/healthService";

interface HeaderProps {
  title: string;
  onOpenSidebar: () => void;
}

export function Header({ title, onOpenSidebar }: HeaderProps) {
  const { state } = useAsyncResource(healthService.getSystemInfo);

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-4 border-b border-slate-200 bg-white/90 px-4 backdrop-blur sm:px-6">
      <button
        type="button"
        className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 lg:hidden"
        onClick={onOpenSidebar}
        aria-label="Open navigation"
      >
        <Icon name="menu" />
      </button>
      <p className="text-sm font-medium text-slate-500">
        APEX <span className="mx-1 text-slate-300">/</span>
        <span className="text-slate-900">{title}</span>
      </p>
      <div className="ml-auto flex items-center gap-2">
        {state.status === "success" && (
          <>
            <span className="hidden text-xs text-slate-500 sm:inline">v{state.data.version}</span>
            <StatusBadge tone="info" label={state.data.environment} />
          </>
        )}
      </div>
    </header>
  );
}
