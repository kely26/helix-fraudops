"use client";

import { useMemo } from "react";

import type {
  AdminUser,
  Alert,
  AlertDetail,
  AuditLog,
  FraudRingAnalysis,
  FraudSimulationRequest,
  FraudSimulationResponse,
  CaseDetail,
  CaseNote,
  DashboardAnalytics,
  DashboardOverview,
  GeneratedReport,
  FraudCaseSummary,
  FraudRuleAdmin,
  HealthSummary,
  Page,
  SystemSetting,
  Transaction,
  TransactionRiskExplanation,
  UserProfile,
  WalletAccountSummary
} from "@/types";

import { useApiQuery } from "@/hooks/use-api-query";
import { buildQueryString } from "@/lib/format";
import {
  addBrowserCaseNote,
  createBrowserRealtimeToken,
  getBrowserAccounts,
  getBrowserAuditLogs,
  getBrowserCaseDetail,
  getBrowserAlerts,
  getBrowserAlertDetail,
  getBrowserCases,
  getBrowserCurrentUser,
  getBrowserDashboardAnalytics,
  getBrowserDashboardOverview,
  getBrowserFraudRingAnalysis,
  getBrowserFraudRules,
  getBrowserGeneratedReports,
  getBrowserHealthSummary,
  getBrowserSettings,
  getBrowserTransactionRiskExplanation,
  getBrowserTransactions,
  getBrowserUsersOptional,
  simulateBrowserFraudScenario,
  generateBrowserDailyReport,
  getBrowserUsers,
  updateBrowserCaseStatus,
  updateBrowserFraudRule,
  updateBrowserSetting
} from "@/services/browser/monitoring-service";

type QueryValue = string | number | boolean | null | undefined;
type QueryInput = string | Record<string, QueryValue>;

function normalizeQuery(query: QueryInput = ""): string {
  return typeof query === "string" ? query : buildQueryString(query);
}

export function useDashboardOverview(initialData?: DashboardOverview) {
  return useApiQuery("dashboard-overview", () => getBrowserDashboardOverview(), { initialData });
}

export function useDashboardAnalytics(query: QueryInput, initialData?: DashboardAnalytics) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(`dashboard-analytics:${normalizedQuery}`, () => getBrowserDashboardAnalytics(normalizedQuery), {
    initialData
  });
}

export function useAlertsFeed(query: QueryInput, initialData?: Page<Alert>) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(`alerts:${normalizedQuery}`, () => getBrowserAlerts(normalizedQuery), { initialData });
}

export function useAlertDetail(alertId: string | null, initialData?: AlertDetail) {
  return useApiQuery(
    `alert-detail:${alertId ?? "none"}`,
    () => getBrowserAlertDetail(alertId as string),
    {
      initialData,
      enabled: Boolean(alertId),
      keepPreviousData: false
    }
  );
}

export function useTransactionsFeed(query: QueryInput, initialData?: Page<Transaction>) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(`transactions:${normalizedQuery}`, () => getBrowserTransactions(normalizedQuery), { initialData });
}

export function useTransactionRiskExplanation(
  transactionId: string | null,
  initialData?: TransactionRiskExplanation
) {
  return useApiQuery(
    `transaction-risk-explanation:${transactionId ?? "none"}`,
    () => getBrowserTransactionRiskExplanation(transactionId as string),
    {
      initialData,
      enabled: Boolean(transactionId),
      keepPreviousData: false
    }
  );
}

export function useAccountsFeed(query: QueryInput, initialData?: Page<WalletAccountSummary>) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(`accounts:${normalizedQuery}`, () => getBrowserAccounts(normalizedQuery), { initialData });
}

export function useFraudRingAnalysis(query: QueryInput, initialData?: FraudRingAnalysis) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(
    `fraud-ring-analysis:${normalizedQuery}`,
    () => getBrowserFraudRingAnalysis(normalizedQuery),
    { initialData }
  );
}

export function useCasesFeed(query: QueryInput, initialData?: Page<FraudCaseSummary>) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(`cases:${normalizedQuery}`, () => getBrowserCases(normalizedQuery), { initialData });
}

export function useCaseDetail(caseId: string, initialData?: CaseDetail) {
  return useApiQuery(`case-detail:${caseId}`, () => getBrowserCaseDetail(caseId), {
    initialData
  });
}

export function useAdminSettings(initialData?: SystemSetting[]) {
  return useApiQuery("admin-settings", () => getBrowserSettings(), { initialData });
}

export function useUserDirectory(initialData?: AdminUser[]) {
  return useApiQuery("admin-users", () => getBrowserUsers(), { initialData });
}

export function useOptionalUserDirectory(enabled: boolean, initialData?: AdminUser[]) {
  return useApiQuery("optional-admin-users", () => getBrowserUsersOptional(), {
    initialData,
    enabled
  });
}

export function useFraudRules(initialData?: FraudRuleAdmin[]) {
  return useApiQuery("admin-fraud-rules", () => getBrowserFraudRules(), { initialData });
}

export function useAuditLogs(query: QueryInput, initialData?: Page<AuditLog>) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(`audit-logs:${normalizedQuery}`, () => getBrowserAuditLogs(normalizedQuery), { initialData });
}

export function useHealthSummary(initialData?: HealthSummary) {
  return useApiQuery("health-summary", () => getBrowserHealthSummary(), { initialData });
}

export function useGeneratedReports(query: QueryInput, initialData?: Page<GeneratedReport>) {
  const normalizedQuery = useMemo(() => normalizeQuery(query), [query]);

  return useApiQuery(`generated-reports:${normalizedQuery}`, () => getBrowserGeneratedReports(normalizedQuery), {
    initialData
  });
}

export function useCurrentUserProfile(initialData?: UserProfile) {
  return useApiQuery("current-user-profile", () => getBrowserCurrentUser(), { initialData });
}

export async function submitCaseStatusUpdate(caseId: string, payload: Parameters<typeof updateBrowserCaseStatus>[1]) {
  return updateBrowserCaseStatus(caseId, payload);
}

export async function submitCaseNote(caseId: string, payload: Parameters<typeof addBrowserCaseNote>[1]): Promise<CaseNote> {
  return addBrowserCaseNote(caseId, payload);
}

export async function submitSystemSettingUpdate(
  key: string,
  payload: Parameters<typeof updateBrowserSetting>[1]
) {
  return updateBrowserSetting(key, payload);
}

export async function submitFraudRuleUpdate(
  ruleId: string,
  payload: Parameters<typeof updateBrowserFraudRule>[1]
) {
  return updateBrowserFraudRule(ruleId, payload);
}

export async function createRealtimeSessionToken() {
  return createBrowserRealtimeToken();
}

export async function submitFraudSimulation(payload: FraudSimulationRequest): Promise<FraudSimulationResponse> {
  return simulateBrowserFraudScenario(payload);
}

export async function submitDailyReportGeneration(payload: {
  generated_for_date?: string;
  provider?: string;
  channel?: string;
}) {
  return generateBrowserDailyReport(payload);
}
