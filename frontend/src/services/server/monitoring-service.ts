import type {
  AdminUser,
  Alert,
  AuditLog,
  CaseDetail,
  DashboardAnalytics,
  DashboardOverview,
  GeneratedReport,
  FraudRingAnalysis,
  FraudCaseSummary,
  FraudRuleAdmin,
  HealthSummary,
  Page,
  SystemSetting,
  Transaction,
  UserProfile,
  WalletAccountSummary
} from "@/types";

import { backendServerGet } from "@/services/server/backend-client";

export function getServerDashboardOverview() {
  return backendServerGet<DashboardOverview>("/reports/overview");
}

export function getServerDashboardAnalytics(query = "") {
  return backendServerGet<DashboardAnalytics>(`/reports/dashboard${query ? `?${query}` : ""}`);
}

export function getServerFraudRingAnalysis(query = "") {
  return backendServerGet<FraudRingAnalysis>(`/fraud/ring-analysis${query ? `?${query}` : ""}`);
}

export function getServerTransactions(query = "") {
  return backendServerGet<Page<Transaction>>(`/transactions${query ? `?${query}` : ""}`);
}

export function getServerAccounts(query = "") {
  return backendServerGet<Page<WalletAccountSummary>>(`/accounts${query ? `?${query}` : ""}`);
}

export function getServerAlerts(query = "") {
  return backendServerGet<Page<Alert>>(`/alerts${query ? `?${query}` : ""}`);
}

export function getServerCases(query = "") {
  return backendServerGet<Page<FraudCaseSummary>>(`/cases${query ? `?${query}` : ""}`);
}

export function getServerCaseDetail(caseId: string) {
  return backendServerGet<CaseDetail>(`/cases/${caseId}`);
}

export function getServerSettings() {
  return backendServerGet<SystemSetting[]>("/admin/settings");
}

export function getServerUsers() {
  return backendServerGet<AdminUser[]>("/admin/users");
}

export function getServerFraudRules() {
  return backendServerGet<FraudRuleAdmin[]>("/admin/fraud-rules");
}

export function getServerCurrentUser() {
  return backendServerGet<UserProfile>("/auth/me");
}

export function getServerAuditLogs(query = "") {
  return backendServerGet<Page<AuditLog>>(`/audit-logs${query ? `?${query}` : ""}`);
}

export function getServerHealthSummary() {
  return backendServerGet<HealthSummary>("/health");
}

export function getServerGeneratedReports(query = "") {
  return backendServerGet<Page<GeneratedReport>>(`/reports/generated${query ? `?${query}` : ""}`);
}
