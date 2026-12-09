import type { IconName } from "@/components/ui";

export interface NavItem {
  label: string;
  path: string;
  icon: IconName;
  /** Short description used by placeholder pages. */
  description: string;
  /** False for sections that are navigation placeholders only. */
  implemented: boolean;
}

/** Single source of truth for sidebar items and their routes. */
export const NAV_ITEMS: readonly NavItem[] = [
  {
    label: "Overview",
    path: "/",
    icon: "overview",
    description: "System status and foundation overview.",
    implemented: true,
  },
  {
    label: "Projects",
    path: "/projects",
    icon: "projects",
    description: "Software projects generated and managed by APEX.",
    implemented: false,
  },
  {
    label: "Agents",
    path: "/agents",
    icon: "agents",
    description: "Specialized AI agents and their registry.",
    implemented: false,
  },
  {
    label: "Tasks",
    path: "/tasks",
    icon: "tasks",
    description: "Units of work planned and executed by agents.",
    implemented: false,
  },
  {
    label: "Approvals",
    path: "/approvals",
    icon: "approvals",
    description: "Human approval queue for sensitive operations.",
    implemented: false,
  },
  {
    label: "Tools",
    path: "/tools",
    icon: "tools",
    description: "Registered tools that agents can invoke.",
    implemented: false,
  },
  {
    label: "Settings",
    path: "/settings",
    icon: "settings",
    description: "Platform, provider, and workspace configuration.",
    implemented: false,
  },
];
