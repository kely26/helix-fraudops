from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import APIError
from app.modules.accounts.models import WalletAccount
from app.modules.customers.models import Customer
from app.modules.devices.models import Device
from app.modules.fraud.engine import FraudRulesEngine
from app.modules.fraud.interfaces import FraudRuleContext
from app.modules.fraud.schemas import (
    FraudGraphCluster,
    FraudGraphEdge,
    FraudGraphNode,
    FraudGraphSummary,
    FraudRingAnalysisResponse,
    FraudRingFilters,
    FraudSimulationRequest,
    FraudSimulationResponse,
    SimulationDeviceRiskProfile,
)
from app.modules.transactions.models import Transaction

DEFAULT_RING_LOOKBACK_DAYS = 14


@dataclass
class _ClusterAccumulator:
    node_ids: set[str]
    edge_count: int = 0
    alert_count: int = 0
    suspicious_transaction_count: int = 0
    total_exposure: float = 0.0
    max_score: float = 0.0
    top_rule_codes: Counter[str] = None  # type: ignore[assignment]
    wallet_labels: set[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.top_rule_codes is None:
            self.top_rule_codes = Counter()
        if self.wallet_labels is None:
            self.wallet_labels = set()


class _UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def add(self, item: str) -> None:
        if item not in self.parent:
            self.parent[item] = item

    def find(self, item: str) -> str:
        parent = self.parent.setdefault(item, item)
        if parent != item:
            self.parent[item] = self.find(parent)
        return self.parent[item]

    def union(self, left: str, right: str) -> None:
        self.add(left)
        self.add(right)
        left_root = self.find(left)
        right_root = self.find(right)
        if left_root != right_root:
            self.parent[right_root] = left_root


def _risk_level_for_score(score: float) -> str:
    if score >= 90:
        return "critical"
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def _applied_ring_filters(filters: FraudRingFilters) -> FraudRingFilters:
    now = datetime.now(timezone.utc)
    return FraudRingFilters(
        date_from=filters.date_from or (now - timedelta(days=DEFAULT_RING_LOOKBACK_DAYS)),
        date_to=filters.date_to or now,
        min_risk_score=filters.min_risk_score,
        limit=filters.limit,
    )


def get_fraud_ring_analysis(db: Session, *, filters: FraudRingFilters) -> FraudRingAnalysisResponse:
    applied_filters = _applied_ring_filters(filters)
    query = (
        select(Transaction)
        .options(
            selectinload(Transaction.source_account).selectinload(WalletAccount.customer),
            selectinload(Transaction.destination_account).selectinload(WalletAccount.customer),
            selectinload(Transaction.initiated_by_customer),
            selectinload(Transaction.beneficiary_customer),
            selectinload(Transaction.device),
            selectinload(Transaction.alerts),
        )
        .where(
            Transaction.occurred_at >= applied_filters.date_from,
            Transaction.occurred_at <= applied_filters.date_to,
            or_(
                Transaction.risk_score >= applied_filters.min_risk_score,
                Transaction.alerts.any(),
            ),
        )
        .order_by(Transaction.risk_score.desc(), Transaction.occurred_at.desc())
        .limit(applied_filters.limit)
    )
    transactions = db.scalars(query).all()

    nodes: dict[str, FraudGraphNode] = {}
    edges: list[FraudGraphEdge] = []
    cluster_union = _UnionFind()
    transaction_to_rule_codes: defaultdict[str, list[str]] = defaultdict(list)

    def upsert_node(node_id: str, **kwargs) -> None:
        cluster_union.add(node_id)
        existing = nodes.get(node_id)
        if existing is None:
            nodes[node_id] = FraudGraphNode(id=node_id, cluster_id="pending", **kwargs)
            return
        if kwargs.get("risk_score") is not None:
            existing.risk_score = max(existing.risk_score or 0.0, float(kwargs["risk_score"]))
        if kwargs.get("severity") and _risk_level_for_score({"low": 10, "medium": 50, "high": 80, "critical": 100}.get(kwargs["severity"], 0)) >= _risk_level_for_score({"low": 10, "medium": 50, "high": 80, "critical": 100}.get(existing.severity or "low", 0)):
            existing.severity = kwargs["severity"]

    def add_edge(source: str, target: str, relation: str, *, weight: float = 1.0, risk_score: float | None = None, metadata: dict | None = None) -> None:
        cluster_union.union(source, target)
        edges.append(
            FraudGraphEdge(
                id=f"{relation}:{source}:{target}",
                source=source,
                target=target,
                relation=relation,
                cluster_id="pending",
                weight=weight,
                risk_score=risk_score,
                metadata=metadata or {},
            )
        )

    for transaction in transactions:
        source_wallet = transaction.source_account
        destination_wallet = transaction.destination_account
        source_customer = transaction.initiated_by_customer
        beneficiary_customer = transaction.beneficiary_customer

        source_wallet_id = f"wallet:{source_wallet.id}"
        destination_wallet_id = f"wallet:{destination_wallet.id}"
        source_customer_id = f"customer:{source_customer.id}"
        beneficiary_customer_id = f"customer:{beneficiary_customer.id}"
        transaction_id = f"transaction:{transaction.id}"

        upsert_node(
            source_wallet_id,
            entity_type="wallet",
            label=source_wallet.account_number_masked,
            secondary_label=source_wallet.provider,
            risk_score=float(source_wallet.risk_score),
            severity=_risk_level_for_score(float(source_wallet.risk_score)),
            emphasis="high" if float(source_wallet.risk_score) >= 70 else "normal",
            metadata={"msisdn": source_wallet.msisdn, "provider": source_wallet.provider},
        )
        upsert_node(
            destination_wallet_id,
            entity_type="wallet",
            label=destination_wallet.account_number_masked,
            secondary_label=destination_wallet.provider,
            risk_score=float(destination_wallet.risk_score),
            severity=_risk_level_for_score(float(destination_wallet.risk_score)),
            emphasis="high" if float(destination_wallet.risk_score) >= 70 else "normal",
            metadata={"msisdn": destination_wallet.msisdn, "provider": destination_wallet.provider},
        )
        upsert_node(
            source_customer_id,
            entity_type="customer",
            label=source_customer.full_name,
            secondary_label=source_customer.phone_number,
            risk_score=float(source_customer.risk_score),
            severity=_risk_level_for_score(float(source_customer.risk_score)),
            metadata={"segment": source_customer.segment},
        )
        upsert_node(
            beneficiary_customer_id,
            entity_type="customer",
            label=beneficiary_customer.full_name,
            secondary_label=beneficiary_customer.phone_number,
            risk_score=float(beneficiary_customer.risk_score),
            severity=_risk_level_for_score(float(beneficiary_customer.risk_score)),
            metadata={"segment": beneficiary_customer.segment},
        )
        upsert_node(
            transaction_id,
            entity_type="transaction",
            label=transaction.external_transaction_id,
            secondary_label=f"{transaction.transaction_type} • {transaction.channel}",
            risk_score=float(transaction.risk_score),
            severity=transaction.risk_level,
            emphasis="critical" if float(transaction.risk_score) >= 90 else ("high" if float(transaction.risk_score) >= 70 else "normal"),
            metadata={
                "amount": float(transaction.amount),
                "currency": transaction.currency,
                "occurred_at": transaction.occurred_at.isoformat(),
                "sim_swap_flag": transaction.sim_swap_flag,
            },
        )
        add_edge(source_customer_id, source_wallet_id, "owns_wallet")
        add_edge(beneficiary_customer_id, destination_wallet_id, "owns_wallet")
        add_edge(source_wallet_id, transaction_id, "initiated", risk_score=float(transaction.risk_score))
        add_edge(transaction_id, destination_wallet_id, "sent_to", risk_score=float(transaction.risk_score))

        if transaction.device is not None:
            device_id = f"device:{transaction.device.device_fingerprint}"
            upsert_node(
                device_id,
                entity_type="device",
                label=transaction.device.device_fingerprint,
                secondary_label=transaction.device.trust_level,
                risk_score=float(transaction.device.trust_score),
                severity=_risk_level_for_score(float(transaction.device.trust_score)),
                emphasis="high" if transaction.device.trust_level in {"suspicious", "compromised"} else "normal",
                metadata={
                    "trust_level": transaction.device.trust_level,
                    "trust_score": transaction.device.trust_score,
                    "device_type": transaction.device.device_type,
                },
            )
            add_edge(device_id, transaction_id, "originated_on", risk_score=float(transaction.risk_score))

        for alert in transaction.alerts:
            alert_id = f"alert:{alert.id}"
            upsert_node(
                alert_id,
                entity_type="alert",
                label=alert.title,
                secondary_label=alert.rule_code,
                risk_score=float(alert.score),
                severity=alert.severity,
                emphasis="critical" if alert.severity == "critical" else "high",
                metadata={"status": alert.status, "detected_at": alert.detected_at.isoformat()},
            )
            add_edge(transaction_id, alert_id, "flagged", risk_score=float(alert.score))
            transaction_to_rule_codes[transaction.id].append(alert.rule_code)

    root_to_cluster_id: dict[str, str] = {}
    for node in nodes.values():
        cluster_root = cluster_union.find(node.id)
        cluster_id = root_to_cluster_id.setdefault(cluster_root, f"cluster-{len(root_to_cluster_id) + 1}")
        node.cluster_id = cluster_id

    for edge in edges:
        edge.cluster_id = nodes[edge.source].cluster_id

    cluster_metrics: defaultdict[str, _ClusterAccumulator] = defaultdict(lambda: _ClusterAccumulator(node_ids=set()))
    for node in nodes.values():
        cluster_metrics[node.cluster_id].node_ids.add(node.id)
        if node.entity_type == "wallet":
            cluster_metrics[node.cluster_id].wallet_labels.add(node.label)
    for edge in edges:
        cluster_metrics[edge.cluster_id].edge_count += 1
    for transaction in transactions:
        cluster_id = nodes[f"transaction:{transaction.id}"].cluster_id
        cluster_metrics[cluster_id].suspicious_transaction_count += 1
        cluster_metrics[cluster_id].total_exposure += float(transaction.amount)
        cluster_metrics[cluster_id].max_score = max(cluster_metrics[cluster_id].max_score, float(transaction.risk_score))
        cluster_metrics[cluster_id].top_rule_codes.update(transaction_to_rule_codes.get(transaction.id, []))
        cluster_metrics[cluster_id].alert_count += len(transaction.alerts)

    clusters = [
        FraudGraphCluster(
            cluster_id=cluster_id,
            label=f"Fraud ring {cluster_id.split('-')[-1]}",
            risk_level=_risk_level_for_score(metrics.max_score),
            suspicious_transaction_count=metrics.suspicious_transaction_count,
            alert_count=metrics.alert_count,
            node_count=len(metrics.node_ids),
            edge_count=metrics.edge_count,
            total_exposure=round(metrics.total_exposure, 2),
            top_rule_codes=[code for code, _ in metrics.top_rule_codes.most_common(3)],
            wallet_labels=sorted(metrics.wallet_labels)[:4],
        )
        for cluster_id, metrics in cluster_metrics.items()
    ]
    risk_rank = {"critical": 4, "high": 3, "medium": 2, "low": 1}
    clusters.sort(
        key=lambda cluster: (risk_rank.get(cluster.risk_level, 0), cluster.alert_count, cluster.total_exposure),
        reverse=True,
    )

    summary = FraudGraphSummary(
        suspicious_transaction_count=len(transactions),
        alert_count=sum(len(transaction.alerts) for transaction in transactions),
        connected_component_count=len(clusters),
        total_exposure=round(sum(float(transaction.amount) for transaction in transactions), 2),
    )
    return FraudRingAnalysisResponse(
        generated_at=datetime.now(timezone.utc),
        filters=applied_filters,
        summary=summary,
        nodes=sorted(nodes.values(), key=lambda node: (node.cluster_id, node.entity_type, node.label)),
        edges=sorted(edges, key=lambda edge: (edge.cluster_id, edge.relation, edge.source, edge.target)),
        clusters=clusters,
    )


def _load_simulation_context(
    db: Session,
    *,
    source_account_id: str,
    destination_account_id: str,
) -> tuple[WalletAccount, Customer, WalletAccount, Customer]:
    source_account = db.scalar(
        select(WalletAccount)
        .options(selectinload(WalletAccount.customer))
        .where(WalletAccount.id == source_account_id)
    )
    destination_account = db.scalar(
        select(WalletAccount)
        .options(selectinload(WalletAccount.customer))
        .where(WalletAccount.id == destination_account_id)
    )
    if source_account is None or source_account.customer is None:
        raise APIError(status_code=404, code="simulation_source_not_found", message="Source account was not found")
    if destination_account is None or destination_account.customer is None:
        raise APIError(
            status_code=404,
            code="simulation_destination_not_found",
            message="Destination account was not found",
        )
    return source_account, source_account.customer, destination_account, destination_account.customer


def _build_device_risk_profile(
    db: Session,
    *,
    source_account: WalletAccount,
    device_id: str | None,
) -> SimulationDeviceRiskProfile:
    device = None
    if device_id:
        device = db.scalar(select(Device).where(Device.device_fingerprint == device_id))
    matches_last_seen_device = bool(device_id and source_account.last_device_id == device_id)
    if device is None and not device_id:
        explanation = "No device fingerprint supplied. The simulator assumes unknown-device conditions."
    elif device is None:
        explanation = (
            f"Device '{device_id}' has not been observed before. This will amplify device-change and anomaly signals."
        )
    elif matches_last_seen_device:
        explanation = (
            f"Device '{device_id}' matches the last device used on the source wallet, lowering takeover suspicion."
        )
    else:
        explanation = (
            f"Device '{device_id}' is known but differs from the last device on the source wallet."
        )
    return SimulationDeviceRiskProfile(
        device_id=device_id,
        is_known_device=device is not None,
        matches_last_seen_device=matches_last_seen_device,
        trust_level=device.trust_level if device else None,
        trust_score=float(device.trust_score) if device else None,
        first_seen_at=device.first_seen_at if device else None,
        last_seen_at=device.last_seen_at if device else None,
        explanation=explanation,
    )


def simulate_transaction_assessment(db: Session, *, payload: FraudSimulationRequest) -> FraudSimulationResponse:
    source_account, customer, destination_account, beneficiary_customer = _load_simulation_context(
        db,
        source_account_id=payload.source_account_id,
        destination_account_id=payload.destination_account_id,
    )
    synthetic_transaction = Transaction(
        id=f"sim-{uuid4()}",
        external_transaction_id=f"SIM-{uuid4().hex[:10].upper()}",
        channel=payload.channel,
        transaction_type=payload.transaction_type,
        status=payload.status,
        currency=payload.currency,
        amount=payload.amount,
        fee_amount=Decimal("0.00"),
        source_account_id=source_account.id,
        destination_account_id=destination_account.id,
        initiated_by_customer_id=customer.id,
        beneficiary_customer_id=beneficiary_customer.id,
        device_id=payload.device_id,
        ip_address=payload.ip_address,
        location_country=payload.geolocation.country_code if payload.geolocation else None,
        location_city=payload.geolocation.city if payload.geolocation else None,
        latitude=payload.geolocation.latitude if payload.geolocation else None,
        longitude=payload.geolocation.longitude if payload.geolocation else None,
        sim_swap_flag=payload.sim_swap_flag,
        occurred_at=payload.occurred_at,
        risk_score=Decimal("0.00"),
        anomaly_score=Decimal("0.00"),
        risk_level="low",
        scoring_summary={},
        ingestion_metadata={"telecom_provider": payload.telecom_provider, "simulation": True},
    )
    assessment = FraudRulesEngine(db).evaluate(
        FraudRuleContext(
            db=db,
            transaction=synthetic_transaction,
            source_account=source_account,
            customer=customer,
            destination_account=destination_account,
            beneficiary_customer=beneficiary_customer,
        )
    )
    device_risk_profile = _build_device_risk_profile(
        db,
        source_account=source_account,
        device_id=payload.device_id,
    )
    scenario_summary = (
        f"{source_account.account_number_masked} to {destination_account.account_number_masked} • "
        f"{float(payload.amount):,.0f} {payload.currency} • {payload.channel}"
    )
    return FraudSimulationResponse(
        scenario_reference=synthetic_transaction.external_transaction_id,
        scenario_summary=scenario_summary,
        assessment=assessment,
        device_risk_profile=device_risk_profile,
    )
