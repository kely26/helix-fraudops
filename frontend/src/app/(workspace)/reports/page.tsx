import { ReportsWorkspace } from "@/components/reports/reports-workspace";
import { getServerGeneratedReports } from "@/services/server/monitoring-service";

export default async function ReportsPage() {
  const reports = await getServerGeneratedReports("page=1&page_size=10&sort_by=created_at&sort_order=desc");
  return <ReportsWorkspace initialReports={reports} />;
}
