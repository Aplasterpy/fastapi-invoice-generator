from sqlalchemy import Column, Integer, String, Float, column
from app.database import Base

# create product table's columns
class Product(Base):
    __tablename__ = 'product'
    id = Column(Integer, primary_key = True, index=True)
    name = Column(String(255))
    price = Column(Float)
    qty = Column(Integer)