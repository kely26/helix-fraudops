export type Page<T> = {
  items: T[];
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
};

export type MetricCard = {
  label: string;
  value: number;
  delta?: number | null;
};

export type DashboardOverview = {
  metrics: MetricCard[];
  alert_severity_breakdown: Record<string, number>;
  top_countries: Record<string, number>;
};

export type AppliedDashboardFilters = {
  date_from: string;
  date_to: string;
  provider: string | null;
  channel: string | null;
  top_n: number;
};

export type DashboardSummaryMetrics = {
  total_transactions_ingested: number;
};

export type BreakdownEntry = {
  key: string;
  count: number;
};

export type FraudTrendPoint = {
  date: string;
  alert_count: number;
  critical_alert_count: number;
  suspicious_transaction_count: number;
  suspicious_volume: number;
};

export type TopRiskyWallet = {
  wallet_account_id: string;
  provider: string;
  msisdn: string;
  account_number_masked: string;
  current_risk_score: number;
  average_transaction_risk_score: number;
  max_transaction_risk_score: number;
  suspicious_transaction_count: number;
  total_transactions: number;
};

export type WalletAccountSummary = {
  id: string;
  customer_id: string;
  provider: string;
  account_number_masked: string;
  msisdn: string;
  account_type: string;
  status: string;
  risk_score: number;
  last_known_country: string | null;
  last_device_id: string | null;
};

export type TopRiskyDevice = {
  device_id: string;
  trust_level: string | null;
  trust_score: number | null;
  average_transaction_risk_score: number;
  max_transaction_risk_score: number;
  suspicious_transaction_count: number;
  total_transactions: number;
  recent_country_hint: string | null;
};

export type AnalystResponseTimeMetric = {
  average_minutes: number | null;
  measured_alerts: number;
};

export type FraudLossPreventedEstimate = {
  estimated_amount: number;
  currency: string;
  methodology: string;
  is_placeholder: boolean;
};

export type DailyTransactionHeatmapCell = {
  date: string;
  hour: number;
  transaction_count: number;
};

export type CaseResolutionStatistics = {
  total_cases: number;
  open_cases: number;
  closed_cases: number;
  confirmed_fraud_cases: number;
  pending_external_info_cases: number;
  average_resolution_hours: number | null;
  resolution_rate: number;
};

export type DashboardAnalytics = {
  generated_at: string;
  filters: AppliedDashboardFilters;
  summary: DashboardSummaryMetrics;
  alerts_by_severity: BreakdownEntry[];
  alerts_by_status: BreakdownEntry[];
  fraud_trend: FraudTrendPoint[];
  top_risky_wallets: TopRiskyWallet[];
  top_risky_devices: TopRiskyDevice[];
  average_analyst_response_time: AnalystResponseTimeMetric;
  fraud_loss_prevented_estimate: FraudLossPreventedEstimate;
  daily_transaction_heatmap: DailyTransactionHeatmapCell[];
  case_resolution_statistics: CaseResolutionStatistics;
};

export type GeneratedReport = {
  id: string;
  report_type: string;
  status: string;
  requested_by_user_id: string | null;
  generated_for_date: string | null;
  provider: string | null;
  channel: string | null;
  filters: Record<string, unknown>;
  artifact_payload: Record<string, unknown> | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
};

export type ReportGenerationAccepted = {
  job: {
    task_id: string;
    queue: string;
    related_entity_type: string | null;
    related_entity_id: string | null;
  };
  report: GeneratedReport;
};

export type Transaction = {
  id: string;
  external_transaction_id: string;
  transaction_type: string;
  status: string;
  channel: string;
  amount: string;
  currency: string;
  fee_amount?: string;
  source_account_id?: string;
  destination_account_id?: string;
  initiated_by_customer_id?: string;
  beneficiary_customer_id?: string;
  device_id?: string | null;
  location_country: string | null;
  location_city: string | null;
  location_region?: string | null;
  location_source?: string | null;
  telecom_provider?: string | null;
  occurred_at: string;
  processed_at?: string | null;
  risk_score: string;
  anomaly_score: string;
  risk_level: string;
  sim_swap_flag?: boolean;
  source_account_masked: string | null;
  destination_account_masked: string | null;
  initiated_by_customer_name: string | null;
  beneficiary_customer_name: string | null;
};

export type Alert = {
  id: string;
  transaction_id: string;
  customer_id: string;
  account_id: string;
  title: string;
  description: string;
  severity: string;
  status: string;
  score: number;
  rule_code: string;
  detected_at: string;
  assigned_to_user_id: string | null;
  case_id: string | null;
  resolution_reason?: string | null;
  resolved_at?: string | null;
};

export type AlertTimelineEvent = {
  id: string;
  action: string;
  actor_user_id: string | null;
  previous_status: string | null;
  new_status: string | null;
  note: string | null;
  event_metadata: Record<string, unknown>;
  occurred_at: string;
};

export type AlertDetail = Alert & {
  fraud_rule_id: string | null;
  risk_score_id: string | null;
  rule_hits: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  timeline: AlertTimelineEvent[];
};

export type FraudCase = {
  id: string;
  case_number: string;
  title: string;
  summary: string;
  status: string;
  priority: string;
  assigned_to_user_id: string | null;
  opened_by_user_id: string;
  resolution_notes?: string | null;
  closed_at?: string | null;
  created_at: string;
  updated_at: string;
};

export type FraudCaseSummary = FraudCase & {
  alert_count: number;
  related_transaction_count: number;
  note_count: number;
  latest_note_preview: string | null;
  latest_event_at: string | null;
};

export type CaseNote = {
  id: string;
  case_id: string;
  author_user_id: string;
  note_text: string;
  is_internal: boolean;
  created_at: string;
};

export type CaseEvent = {
  id: string;
  action: string;
  actor_user_id: string | null;
  previous_status: string | null;
  new_status: string | null;
  note: string | null;
  event_metadata: Record<string, unknown>;
  occurred_at: string;
};

export type CaseTransaction = {
  id: string;
  transaction_id: string;
  linked_by_user_id: string | null;
  note: string | null;
  created_at: string;
  external_transaction_id: string;
  transaction_type: string;
  status: string;
  currency: string;
  amount: number;
  occurred_at: string;
  risk_score: number;
  risk_level: string;
};

export type CaseDetail = FraudCase & {
  alerts: Alert[];
  notes: CaseNote[];
  related_transactions: CaseTransaction[];
  timeline: CaseEvent[];
};

export type SystemSetting = {
  id: string;
  key: string;
  value: Record<string, unknown>;
  description: string | null;
  updated_by_user_id: string | null;
};

export type AdminUser = {
  id: string;
  email: string;
  full_name: string;
  role: string;
  status: string;
};

export type AssignAlertPayload = {
  assigned_to_user_id: string;
  note?: string;
};

export type EscalateAlertPayload = {
  reason: string;
  assigned_to_user_id?: string;
};

export type CloseAlertPayload = {
  resolution_status: "false_positive" | "confirmed_fraud" | "resolved";
  resolution_reason: string;
};

export type CaseStatusUpdatePayload = {
  status: "new" | "active" | "pending_external_info" | "confirmed_fraud" | "closed";
  note?: string;
  resolution_notes?: string;
};

export type CaseNotePayload = {
  note_text: string;
  is_internal?: boolean;
};

export type FraudRuleAdmin = {
  id: string;
  code: string;
  name: string;
  description: string;
  category: string;
  status: string;
  default_severity: string;
  threshold_value: string | number | null;
  weight: string | number;
  version: number;
  config_payload: Record<string, unknown>;
};

export type UserProfile = {
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  roles: string[];
  permissions: string[];
  status: string;
  last_login_at: string | null;
};

export type AuditLog = {
  id: string;
  actor_user_id: string | null;
  actor_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  outcome: string;
  is_sensitive: boolean;
  event_metadata: Record<string, unknown>;
  before_snapshot: Record<string, unknown> | null;
  after_snapshot: Record<string, unknown> | null;
  ip_address: string | null;
  user_agent: string | null;
  correlation_id: string | null;
  previous_integrity_hash: string | null;
  integrity_hash: string | null;
  occurred_at: string;
};

export type HealthSummary = {
  status: string;
  service: string;
  environment: string;
  version: string;
};

export type RuleHit = {
  code: string;
  title: string;
  category: string;
  score: number;
  confidence: number;
  severity: string;
  description: string;
  explanation: string;
  evidence: Record<string, unknown>;
  fraud_rule_id: string | null;
};

export type ScoreContribution = {
  signal_type: string;
  signal_code: string;
  signal_name: string;
  raw_score: number;
  normalized_score: number;
  weight: number;
  weighted_score: number;
  confidence: number;
  severity: string;
  explanation: string;
  evidence: Record<string, unknown>;
};

export type FraudAssessment = {
  transaction_id: string;
  evaluated_at: string;
  total_score: number;
  rules_score: number;
  anomaly_score: number;
  ml_score: number;
  confidence_score: number;
  risk_level: string;
  severity_band: string;
  alert_recommended: boolean;
  scoring_strategy: string;
  weight_configuration: Record<string, number>;
  alert_id: string | null;
  risk_score_id: string | null;
  primary_rule_code: string | null;
  primary_rule_id: string | null;
  triggered_rules: RuleHit[];
  score_breakdown: ScoreContribution[];
};

export type RiskScoreHistoryPoint = {
  risk_score_id: string;
  evaluated_at: string;
  total_score: number;
  anomaly_score: number;
  confidence_score: number;
  severity_band: string;
};

export type TransactionRiskExplanation = {
  transaction_id: string;
  external_transaction_id: string;
  latest_risk_score_id: string;
  total_score: number;
  rules_score: number;
  anomaly_score: number;
  ml_score: number;
  confidence_score: number;
  risk_level: string;
  severity_band: string;
  scoring_strategy: string;
  model_version: string | null;
  rules_version: string | null;
  evaluated_at: string;
  primary_rule_code: string | null;
  triggered_rules: RuleHit[];
  score_breakdown: ScoreContribution[];
  historical_scores: RiskScoreHistoryPoint[];
};

export type FraudGraphNode = {
  id: string;
  entity_type: string;
  label: string;
  secondary_label: string | null;
  risk_score: number | null;
  severity: string | null;
  cluster_id: string;
  emphasis: string;
  metadata: Record<string, unknown>;
};

export type FraudGraphEdge = {
  id: string;
  source: string;
  target: string;
  relation: string;
  cluster_id: string;
  weight: number;
  risk_score: number | null;
  metadata: Record<string, unknown>;
};

export type FraudGraphCluster = {
  cluster_id: string;
  label: string;
  risk_level: string;
  suspicious_transaction_count: number;
  alert_count: number;
  node_count: number;
  edge_count: number;
  total_exposure: number;
  top_rule_codes: string[];
  wallet_labels: string[];
};

export type FraudGraphSummary = {
  suspicious_transaction_count: number;
  alert_count: number;
  connected_component_count: number;
  total_exposure: number;
};

export type FraudRingFilters = {
  date_from: string;
  date_to: string;
  min_risk_score: number;
  limit: number;
};

export type FraudRingAnalysis = {
  generated_at: string;
  filters: FraudRingFilters;
  summary: FraudGraphSummary;
  nodes: FraudGraphNode[];
  edges: FraudGraphEdge[];
  clusters: FraudGraphCluster[];
};

export type LiveAlertStreamAlert = {
  id: string;
  title: string;
  severity: string;
  status: string;
  score: number;
  rule_code: string;
  detected_at: string;
  account_id: string;
  customer_id: string;
  transaction_id: string;
  assigned_to_user_id: string | null;
};

export type LiveAlertStreamSummary = {
  total_open: number;
  escalated_count: number;
  critical_open_count: number;
  unassigned_count: number;
};

export type LiveAlertStreamSnapshot = {
  generated_at: string;
  summary: LiveAlertStreamSummary;
  recent_alerts: LiveAlertStreamAlert[];
};

export type RealtimeToken = {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
};

export type FraudSimulationRequest = {
  source_account_id: string;
  destination_account_id: string;
  amount: number;
  currency: string;
  channel: string;
  transaction_type: string;
  status: string;
  device_id?: string | null;
  telecom_provider?: string | null;
  ip_address?: string | null;
  geolocation?: {
    country_code?: string | null;
    city?: string | null;
    latitude?: number | null;
    longitude?: number | null;
  } | null;
  sim_swap_flag?: boolean;
  occurred_at: string;
};

export type SimulationDeviceRiskProfile = {
  device_id: string | null;
  is_known_device: boolean;
  matches_last_seen_device: boolean;
  trust_level: string | null;
  trust_score: number | null;
  first_seen_at: string | null;
  last_seen_at: string | null;
  explanation: string;
};

export type FraudSimulationResponse = {
  scenario_reference: string;
  scenario_summary: string;
  assessment: FraudAssessment;
  device_risk_profile: SimulationDeviceRiskProfile;
};

export type FraudRuleUpdatePayload = {
  name?: string;
  description?: string;
  category?: string;
  status?: string;
  default_severity?: string;
  threshold_value?: number | null;
  weight?: number | null;
  config_payload?: Record<string, unknown>;
};

export type SystemSettingUpdatePayload = {
  value: Record<string, unknown>;
  description?: string | null;
};
