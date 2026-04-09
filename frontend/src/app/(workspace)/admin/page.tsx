import { AdminWorkspace } from "@/components/admin/admin-workspace";
import {
  getServerAuditLogs,
  getServerFraudRules,
  getServerHealthSummary,
  getServerSettings,
  getServerUsers
} from "@/services/server/monitoring-service";

export default async function AdminPage() {
  const [settings, users, rules, auditLogs, health] = await Promise.all([
    getServerSettings(),
    getServerUsers(),
    getServerFraudRules(),
    getServerAuditLogs("page=1&page_size=10&sort_by=occurred_at&sort_order=desc"),
    getServerHealthSummary()
  ]);

  return (
    <AdminWorkspace
      initialSettings={settings}
      initialUsers={users}
      initialRules={rules}
      initialAuditLogs={auditLogs}
      initialHealth={health}
    />
  );
}
