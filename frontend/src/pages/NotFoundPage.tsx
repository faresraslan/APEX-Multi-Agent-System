import { Link } from "react-router";

import { Card, PageHeader } from "@/components/ui";

export function NotFoundPage() {
  return (
    <>
      <PageHeader title="Page not found" />
      <Card>
        <p className="text-sm text-slate-600">
          The requested page does not exist.{" "}
          <Link to="/" className="font-medium text-brand-600 hover:text-brand-700">
            Return to Overview
          </Link>
        </p>
      </Card>
    </>
  );
}
