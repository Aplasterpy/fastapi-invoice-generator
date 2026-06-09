from sqlalchemy import Column, Integer, String
from app.database import Base
from sqlalchemy.orm import relationship

class Customer(Base):
    __tablename__ = 'customer'
    
    # database columns create
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255))
    email = Column(String(255), unique=True, nullable=False)
    invoices = relationship("Invoice", back_populates = "customer")