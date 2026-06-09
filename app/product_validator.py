from pydantic import BaseModel

class product_validate(BaseModel):
    name:str
    price: float
    qty: int