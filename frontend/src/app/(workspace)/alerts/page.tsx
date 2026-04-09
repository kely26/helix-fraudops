import { AlertsWorkspace } from "@/components/alerts/alerts-workspace";
import { getServerAlerts } from "@/services/server/monitoring-service";

export default async function AlertsPage() {
  const alerts = await getServerAlerts("page=1&page_size=20&sort_by=detected_at&sort_order=desc");
  return <AlertsWorkspace initialAlerts={alerts} />;
}
