import { IntelligenceWorkspace } from "@/components/intelligence/intelligence-workspace";
import {
  getServerAccounts,
  getServerDashboardAnalytics,
  getServerFraudRingAnalysis
} from "@/services/server/monitoring-service";

export default async function IntelligencePage() {
  const [graph, accounts, analytics] = await Promise.all([
    getServerFraudRingAnalysis("limit=30&min_risk_score=60"),
    getServerAccounts("page=1&page_size=40"),
    getServerDashboardAnalytics("top_n=6")
  ]);

  return (
    <IntelligenceWorkspace
      initialGraph={graph}
      initialAccounts={accounts}
      initialAnalytics={analytics}
    />
  );
}
