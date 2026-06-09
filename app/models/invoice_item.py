from sqlalchemy import Column, Integer, String, Float, ForeignKey
from app.database import Base
from sqlalchemy.orm import relationship

# Create the invoice_item table's columns
class InvoiceItem(Base):
    __tablename__ = 'invoice_item'
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey('invoices.id'))
    product_id = Column(Integer, ForeignKey('product.id'))  
    qty = Column(Integer, nullable=False)
    subtotal = Column(Float, nullable=False)

    # invoice = relationship('Invoice', back_populates = 'invoice_items')
    product = relationship("Product")