from pydantic import BaseModel, ConfigDict


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    external_customer_ref: str
    full_name: str
    phone_number: str
    email: str | None
    segment: str
    country_code: str
    kyc_status: str
    risk_score: float

