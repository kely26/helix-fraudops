from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.modules.transactions.models import LocationSource, TransactionStatus, TransactionType
from app.worker.schemas import JobEnqueueResponse


class TransactionIngestStatus(StrEnum):
    CREATED = "created"
    DUPLICATE = "duplicate"
    FAILED = "failed"


class TransactionPartyReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str | None = None
    customer_id: str | None = None
    msisdn: str | None = Field(default=None, min_length=8, max_length=32)

    @model_validator(mode="after")
    def validate_party_reference(self) -> "TransactionPartyReference":
        if not self.account_id and not self.msisdn:
            raise ValueError("Either account_id or msisdn must be provided.")
        return self


class TransactionGeolocationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_type: str = Field(default=LocationSource.IP_GEO.value)
    country_code: str | None = Field(default=None, min_length=2, max_length=3)
    region: str | None = Field(default=None, max_length=128)
    city: str | None = Field(default=None, max_length=128)
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    accuracy_meters: int | None = Field(default=None, ge=0)
    asn: str | None = Field(default=None, max_length=64)
    mcc: str | None = Field(default=None, max_length=8)
    mnc: str | None = Field(default=None, max_length=8)
    raw_provider_payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("source_type")
    @classmethod
    def validate_source_type(cls, value: str) -> str:
        normalized = value.lower().strip()
        allowed = {item.value for item in LocationSource}
        if normalized not in allowed:
            raise ValueError(f"Unsupported location source type '{value}'.")
        return normalized

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.upper().strip()


class TransactionIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_transaction_id: str = Field(min_length=3, max_length=64)
    channel: str = Field(default="mobile_app", min_length=2, max_length=32)
    telecom_provider: str | None = Field(default=None, min_length=2, max_length=64)
    sender: TransactionPartyReference
    receiver: TransactionPartyReference
    transaction_type: str
    status: str = TransactionStatus.COMPLETED.value
    currency: str = "UGX"
    amount: Decimal = Field(gt=0)
    fee_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    device_id: str | None = None
    ip_address: str | None = None
    geolocation: TransactionGeolocationRequest | None = None
    sim_swap_flag: bool = False
    timestamp: datetime
    ingestion_metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def normalize_legacy_payload(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value

        data = dict(value)
        if "timestamp" not in data and "occurred_at" in data:
            data["timestamp"] = data["occurred_at"]
        if "telecom_provider" not in data and "provider" in data:
            data["telecom_provider"] = data["provider"]

        if "sender" not in data:
            sender_account_id = data.get("sender_account_id") or data.get("source_account_id")
            sender_customer_id = data.get("sender_customer_id") or data.get("initiated_by_customer_id")
            sender_msisdn = data.get("sender_msisdn")
            if sender_account_id or sender_customer_id or sender_msisdn:
                data["sender"] = {
                    "account_id": sender_account_id,
                    "customer_id": sender_customer_id,
                    "msisdn": sender_msisdn,
                }

        if "receiver" not in data:
            receiver_account_id = data.get("receiver_account_id") or data.get("destination_account_id")
            receiver_customer_id = data.get("receiver_customer_id") or data.get("beneficiary_customer_id")
            receiver_msisdn = data.get("receiver_msisdn")
            if receiver_account_id or receiver_customer_id or receiver_msisdn:
                data["receiver"] = {
                    "account_id": receiver_account_id,
                    "customer_id": receiver_customer_id,
                    "msisdn": receiver_msisdn,
                }

        if "geolocation" not in data:
            geolocation_fields = {
                "country_code": data.get("location_country"),
                "region": data.get("location_region"),
                "city": data.get("location_city"),
                "latitude": data.get("latitude"),
                "longitude": data.get("longitude"),
                "accuracy_meters": data.get("accuracy_meters"),
                "source_type": data.get("location_source"),
                "asn": data.get("asn"),
                "mcc": data.get("mcc"),
                "mnc": data.get("mnc"),
                "raw_provider_payload": data.get("raw_provider_payload"),
            }
            if any(field is not None for field in geolocation_fields.values()):
                data["geolocation"] = geolocation_fields

        for legacy_key in (
            "occurred_at",
            "provider",
            "source_account_id",
            "destination_account_id",
            "initiated_by_customer_id",
            "beneficiary_customer_id",
            "sender_account_id",
            "receiver_account_id",
            "sender_customer_id",
            "receiver_customer_id",
            "sender_msisdn",
            "receiver_msisdn",
            "location_country",
            "location_region",
            "location_city",
            "latitude",
            "longitude",
            "accuracy_meters",
            "location_source",
            "asn",
            "mcc",
            "mnc",
            "raw_provider_payload",
        ):
            data.pop(legacy_key, None)

        return data

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        normalized = value.upper().strip()
        if not 3 <= len(normalized) <= 8:
            raise ValueError("Currency code must be between 3 and 8 characters.")
        return normalized

    @field_validator("channel")
    @classmethod
    def normalize_channel(cls, value: str) -> str:
        return value.lower().strip()

    @field_validator("transaction_type")
    @classmethod
    def validate_transaction_type(cls, value: str) -> str:
        normalized = value.lower().strip()
        allowed = {item.value for item in TransactionType}
        if normalized not in allowed:
            raise ValueError(f"Unsupported transaction type '{value}'.")
        return normalized

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = value.lower().strip()
        allowed = {item.value for item in TransactionStatus}
        if normalized not in allowed:
            raise ValueError(f"Unsupported transaction status '{value}'.")
        return normalized

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class BulkTransactionIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transactions: list[TransactionIngestRequest] = Field(min_length=1, max_length=500)
    continue_on_error: bool = True


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    external_transaction_id: str
    channel: str
    transaction_type: str
    status: str
    currency: str
    amount: Decimal
    fee_amount: Decimal
    source_account_id: str
    destination_account_id: str
    initiated_by_customer_id: str
    beneficiary_customer_id: str
    device_id: str | None
    location_country: str | None
    location_city: str | None
    sim_swap_flag: bool
    occurred_at: datetime
    processed_at: datetime | None
    risk_score: Decimal
    anomaly_score: Decimal
    risk_level: str
    telecom_provider: str | None = None
    location_region: str | None = None
    location_source: str | None = None
    source_account_masked: str | None = None
    destination_account_masked: str | None = None
    initiated_by_customer_name: str | None = None
    beneficiary_customer_name: str | None = None


class IngestErrorResponse(BaseModel):
    code: str
    message: str


class TransactionIngestResponse(BaseModel):
    ingest_status: str
    fraud_evaluation_enqueued: bool
    idempotency_key: str | None = None
    transaction: TransactionResponse


class BulkTransactionIngestItemResponse(BaseModel):
    item_index: int
    external_transaction_id: str | None = None
    ingest_status: str
    fraud_evaluation_enqueued: bool = False
    transaction: TransactionResponse | None = None
    error: IngestErrorResponse | None = None


class BulkTransactionIngestResponse(BaseModel):
    request_idempotency_key: str | None = None
    total_received: int
    created_count: int
    duplicate_count: int
    failed_count: int
    results: list[BulkTransactionIngestItemResponse]


class BulkTransactionAssessRequest(BaseModel):
    transaction_ids: list[str] = Field(min_length=1, max_length=500)


class BulkTransactionAssessAcceptedResponse(BaseModel):
    job: JobEnqueueResponse
    transaction_count: int
