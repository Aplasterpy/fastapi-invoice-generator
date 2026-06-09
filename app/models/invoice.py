from sqlalchemy import Column, Integer, String, Float, ForeignKey
from app.database import Base
from sqlalchemy.orm import relationship

# Create the invoice table's columns
class Invoice(Base):
    __tablename__ = 'invoices'
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey('customer.id'))
    total_amount = Column(Float)
    
    # Relationship with the customer table for get the all invoice data with customer data access
    customer = relationship("Customer", back_populates = 'invoices')
    # invoice_items = relationship("InvoiceItem", back_populates = 'invoice')