import { CommandCenterWorkspace } from "@/components/dashboard/command-center-workspace";
import {
  getServerAlerts,
  getServerDashboardAnalytics,
  getServerDashboardOverview,
  getServerCases,
  getServerTransactions
} from "@/services/server/monitoring-service";

export default async function HomePage() {
  const [overview, analytics, alerts, transactions, cases] = await Promise.all([
    getServerDashboardOverview(),
    getServerDashboardAnalytics("top_n=5"),
    getServerAlerts("page=1&page_size=6&status=open"),
    getServerTransactions("page=1&page_size=6&sort_by=risk_score&sort_order=desc"),
    getServerCases("page=1&page_size=5&sort_by=created_at&sort_order=desc")
  ]);

  return (
    <CommandCenterWorkspace
      initialOverview={overview}
      initialAnalytics={analytics}
      initialAlerts={alerts}
      initialTransactions={transactions}
      initialCases={cases}
    />
  );
}
