import { AnalyticsWorkspace } from "@/components/analytics/analytics-workspace";
import { getServerDashboardAnalytics } from "@/services/server/monitoring-service";

export default async function AnalyticsPage() {
  const analytics = await getServerDashboardAnalytics("top_n=5");
  return <AnalyticsWorkspace initialAnalytics={analytics} />;
}
