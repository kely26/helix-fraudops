from pydantic import BaseModel, ConfigDict


class WalletAccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer_id: str
    provider: str
    account_number_masked: str
    msisdn: str
    account_type: str
    status: str
    risk_score: float
    last_known_country: str | None
    last_device_id: str | None

