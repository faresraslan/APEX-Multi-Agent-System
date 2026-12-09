import type { RouteObject } from "react-router";

import { NAV_ITEMS } from "@/components/layout";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { PlaceholderPage } from "@/pages/PlaceholderPage";

/** Application route table (shared by the browser router and tests). */
export const routes: RouteObject[] = [
  {
    path: "/",
    element: <DashboardLayout />,
    children: [
      { index: true, element: <OverviewPage /> },
      ...NAV_ITEMS.filter((item) => !item.implemented).map((item) => ({
        path: item.path.slice(1),
        element: <PlaceholderPage item={item} />,
      })),
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];
