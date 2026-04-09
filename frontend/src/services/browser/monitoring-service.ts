import type {
  AdminUser,
  Alert,
  AlertDetail,
  AuditLog,
  AssignAlertPayload,
  CaseDetail,
  CaseNote,
  CaseNotePayload,
  CaseStatusUpdatePayload,
  CloseAlertPayload,
  DashboardAnalytics,
  DashboardOverview,
  FraudRingAnalysis,
  FraudSimulationRequest,
  FraudSimulationResponse,
  GeneratedReport,
  EscalateAlertPayload,
  FraudCaseSummary,
  FraudRuleAdmin,
  FraudRuleUpdatePayload,
  HealthSummary,
  Page,
  ReportGenerationAccepted,
  RealtimeToken,
  SystemSetting,
  SystemSettingUpdatePayload,
  Transaction,
  TransactionRiskExplanation,
  UserProfile,
  WalletAccountSummary
} from "@/types";

import { browserGet, browserPost, browserPut } from "@/services/browser/http";

const monitoringBasePath = "/api/monitoring";

export function getBrowserDashboardOverview() {
  return browserGet<DashboardOverview>(`${monitoringBasePath}/reports/overview`);
}

export function getBrowserDashboardAnalytics(query = "") {
  return browserGet<DashboardAnalytics>(
    `${monitoringBasePath}/reports/dashboard${query ? `?${query}` : ""}`
  );
}

export function getBrowserFraudRingAnalysis(query = "") {
  return browserGet<FraudRingAnalysis>(
    `${monitoringBasePath}/fraud/ring-analysis${query ? `?${query}` : ""}`
  );
}

export function getBrowserTransactionRiskExplanation(transactionId: string) {
  return browserGet<TransactionRiskExplanation>(
    `${monitoringBasePath}/fraud/transactions/${transactionId}/explanation`
  );
}

export function getBrowserTransactions(query = "") {
  return browserGet<Page<Transaction>>(`${monitoringBasePath}/transactions${query ? `?${query}` : ""}`);
}

export function getBrowserAccounts(query = "") {
  return browserGet<Page<WalletAccountSummary>>(
    `${monitoringBasePath}/accounts${query ? `?${query}` : ""}`
  );
}

export function getBrowserAlerts(query = "") {
  return browserGet<Page<Alert>>(`${monitoringBasePath}/alerts${query ? `?${query}` : ""}`);
}

export function getBrowserAlertDetail(alertId: string) {
  return browserGet<AlertDetail>(`${monitoringBasePath}/alerts/${alertId}`);
}

export function assignBrowserAlert(alertId: string, payload: AssignAlertPayload) {
  return browserPost<Alert>(`${monitoringBasePath}/alerts/${alertId}/assign`, payload);
}

export function escalateBrowserAlert(alertId: string, payload: EscalateAlertPayload) {
  return browserPost<Alert>(`${monitoringBasePath}/alerts/${alertId}/escalate`, payload);
}

export function closeBrowserAlert(alertId: string, payload: CloseAlertPayload) {
  return browserPost<Alert>(`${monitoringBasePath}/alerts/${alertId}/close`, payload);
}

export function getBrowserCases(query = "") {
  return browserGet<Page<FraudCaseSummary>>(`${monitoringBasePath}/cases${query ? `?${query}` : ""}`);
}

export function getBrowserCaseDetail(caseId: string) {
  return browserGet<CaseDetail>(`${monitoringBasePath}/cases/${caseId}`);
}

export function updateBrowserCaseStatus(caseId: string, payload: CaseStatusUpdatePayload) {
  return browserPost<FraudCaseSummary>(`${monitoringBasePath}/cases/${caseId}/status`, payload);
}

export function addBrowserCaseNote(caseId: string, payload: CaseNotePayload) {
  return browserPost<CaseNote>(`${monitoringBasePath}/cases/${caseId}/notes`, payload);
}

export function getBrowserSettings() {
  return browserGet<SystemSetting[]>(`${monitoringBasePath}/admin/settings`);
}

export function updateBrowserSetting(key: string, payload: SystemSettingUpdatePayload) {
  return browserPut<SystemSetting>(`${monitoringBasePath}/admin/settings/${encodeURIComponent(key)}`, payload);
}

export function getBrowserUsers() {
  return browserGet<AdminUser[]>(`${monitoringBasePath}/admin/users`);
}

export async function getBrowserUsersOptional() {
  try {
    return await browserGet<AdminUser[]>(`${monitoringBasePath}/admin/users`, {
      suppressForbiddenRedirect: true
    });
  } catch {
    return [] as AdminUser[];
  }
}

export function getBrowserFraudRules() {
  return browserGet<FraudRuleAdmin[]>(`${monitoringBasePath}/admin/fraud-rules`);
}

export function updateBrowserFraudRule(ruleId: string, payload: FraudRuleUpdatePayload) {
  return browserPut<FraudRuleAdmin>(`${monitoringBasePath}/admin/fraud-rules/${ruleId}`, payload);
}

export function getBrowserAuditLogs(query = "") {
  return browserGet<Page<AuditLog>>(`${monitoringBasePath}/audit-logs${query ? `?${query}` : ""}`);
}

export function getBrowserHealthSummary() {
  return browserGet<HealthSummary>(`${monitoringBasePath}/health`);
}

export function getBrowserCurrentUser() {
  return browserGet<UserProfile>(`${monitoringBasePath}/auth/me`);
}

export function getBrowserGeneratedReports(query = "") {
  return browserGet<Page<GeneratedReport>>(
    `${monitoringBasePath}/reports/generated${query ? `?${query}` : ""}`
  );
}

export function generateBrowserDailyReport(payload: { generated_for_date?: string; provider?: string; channel?: string }) {
  return browserPost<ReportGenerationAccepted>(`${monitoringBasePath}/reports/daily/generate`, payload);
}

export function createBrowserRealtimeToken() {
  return browserPost<RealtimeToken>(`${monitoringBasePath}/auth/realtime-token`, {});
}

export function simulateBrowserFraudScenario(payload: FraudSimulationRequest) {
  return browserPost<FraudSimulationResponse>(`${monitoringBasePath}/fraud/simulate`, payload);
}
