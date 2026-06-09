from pydantic import BaseModel

class invoice_item_validate(BaseModel):
    invoice_id: int
    product_id: int
    qty: int
    # subtotal: float