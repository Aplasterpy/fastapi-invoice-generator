from pydantic import BaseModel

class invoice_validate(BaseModel):
    customer_id: int
    total_amount: float