import { NavLink } from "react-router";

import logoUrl from "@/assets/apex-logo.svg";
import { Icon } from "@/components/ui";

import { NAV_ITEMS } from "./navigation";

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

export function Sidebar({ open, onClose }: SidebarProps) {
  return (
    <>
      {/* Mobile backdrop */}
      <div
        className={`fixed inset-0 z-30 bg-slate-900/50 transition-opacity lg:hidden ${
          open ? "opacity-100" : "pointer-events-none opacity-0"
        }`}
        onClick={onClose}
        aria-hidden="true"
      />
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-sidebar text-slate-300 transition-transform lg:static lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
        aria-label="Primary"
      >
        <div className="flex h-16 items-center justify-between gap-3 border-b border-white/5 px-5">
          <div className="flex items-center gap-3">
            <img src={logoUrl} alt="" className="h-8 w-8" />
            <div className="leading-tight">
              <p className="text-base font-semibold tracking-wide text-white">APEX</p>
              <p className="text-[11px] text-slate-400">Multi-Agent AI Dev System</p>
            </div>
          </div>
          <button
            type="button"
            className="rounded-md p-1 text-slate-400 hover:bg-sidebar-hover hover:text-white lg:hidden"
            onClick={onClose}
            aria-label="Close navigation"
          >
            <Icon name="close" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              onClick={onClose}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? "bg-sidebar-active text-white shadow-[inset_3px_0_0_var(--color-accent-400)]"
                    : "text-slate-400 hover:bg-sidebar-hover hover:text-slate-100"
                }`
              }
            >
              <Icon name={item.icon} className="h-5 w-5 shrink-0" />
              <span className="flex-1">{item.label}</span>
              {!item.implemented && (
                <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  Soon
                </span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-white/5 px-5 py-4 text-xs text-slate-500">
          Foundation stage · Task 01
        </div>
      </aside>
    </>
  );
}
