import os
import io
import secrets
import hashlib
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import engine, Base, SessionLocal
from app.models.customer import Customer 
from app.email_validator import emailvalidate

from app.models.product import Product
from app.product_validator import product_validate

from app.models.invoice import Invoice
from app.invoice_validator import invoice_validate
from app.models.invoice_item import InvoiceItem
from app.invoice_item_validator import invoice_item_validate

from app.pdf_generator import generate_invoice_pdf

# create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI()

# Security Setup
security = HTTPBearer(auto_error=False)

# In-memory session store
active_sessions = set()

# Default admin credentials
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9" # sha256 of "admin123"

# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to check session token
def get_current_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    if token not in active_sessions:
        raise HTTPException(status_code=401, detail="Session expired or invalid token")
    return token

class LoginRequest(BaseModel):
    username: str
    password: str

# Mount static folder
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Serve UI at Home route
@app.get("/")
def home():
    return FileResponse(os.path.join(static_dir, "index.html"))

# ***************************  Auth API's  ***************************
@app.post("/admin/login")
def admin_login(payload: LoginRequest):
    hashed_input = hashlib.sha256(payload.password.encode()).hexdigest()
    if payload.username != ADMIN_USERNAME or hashed_input != ADMIN_PASSWORD_HASH:
        raise HTTPException(status_code=401, detail="Invalid username or password")
        
    token = secrets.token_hex(32)
    active_sessions.add(token)
    return {"token": token, "message": "Login successful"}

@app.post("/admin/logout")
def admin_logout(token: str = Depends(get_current_admin)):
    if token in active_sessions:
        active_sessions.remove(token)
    return {"message": "Logged out successfully"}

# ***************************  Customer API's  ***************************
# Create route for customer creation
@app.post("/customer/create", dependencies=[Depends(get_current_admin)])
def create_customer(customer: list[emailvalidate], dB: Session = Depends(get_db)):
    created_customer = []
    
    for cust in customer:
        new_customer = Customer(
            name=cust.name,
            email=cust.email
        )
        dB.add(new_customer)
        created_customer.append(new_customer)
        
    dB.commit()
    for new_customer in created_customer:
        dB.refresh(new_customer)
        
    if created_customer:
        last_customer = created_customer[-1]
        return {
            "id": last_customer.id,
            "name": last_customer.name,
            "email": last_customer.email,
            "message": "Customer created successfully..."
        }
    return {"message": "No customer created"}

# Get all customers data (Paginated & Searchable)
@app.get("/allcustomer", dependencies=[Depends(get_current_admin)])
def get_all_customer(page: int = 1, limit: int = 10, search: str = None, dB: Session = Depends(get_db)):
    query = dB.query(Customer)
    if search:
        query = query.filter(Customer.name.like(f"%{search}%") | Customer.email.like(f"%{search}%"))
        
    total = query.count()
    offset = (page - 1) * limit
    customers = query.offset(offset).limit(limit).all()
    
    return {
        "items": [{
            "id": c.id,
            "name": c.name,
            "email": c.email
        } for c in customers],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit if total > 0 else 1
    }

# Get the customer data by ID
@app.get("/customer/{customer_id}", dependencies=[Depends(get_current_admin)])
def get_customer_by_id(customer_id: int, dB: Session = Depends(get_db)):
    customer = dB.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail='Customer not found!')
    return customer

# customer data update by ID
@app.put("/update_customer/{customer_id}", dependencies=[Depends(get_current_admin)])
def update_customer_by_id(customer_id: int, customer: emailvalidate, dB: Session = Depends(get_db)):
    existing_customer = dB.query(Customer).filter(Customer.id == customer_id).first()
    if not existing_customer:
        raise HTTPException(status_code=404, detail='Customer not found!')
    
    existing_customer.name = customer.name
    existing_customer.email = customer.email
    
    dB.commit()
    dB.refresh(existing_customer)
    
    return {
        "id": existing_customer.id,
        "name": existing_customer.name,
        "email": existing_customer.email,
        "message": "Customer updated successfully..."
    }

# customer data delete by ID
@app.delete("/delete_customer/{customer_id}", dependencies=[Depends(get_current_admin)])
def delete_customer_by_id(customer_id: int, dB: Session = Depends(get_db)):
    customer = dB.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found!")

    invoice_exist = dB.query(Invoice).filter(Invoice.customer_id == customer_id).first()
    if invoice_exist:
        raise HTTPException(status_code=400, detail="Customer has invoices. Cannot delete.")

    dB.delete(customer)
    dB.commit()
    return {"message": "Customer deleted successfully..."}

# ***************************  Product API's  ***************************
# create product data
@app.post("/product/create", dependencies=[Depends(get_current_admin)])
def create_product(product: list[product_validate], dB: Session = Depends(get_db)):
    created_products = []
    
    for prod in product:
        new_product = Product(
            name=prod.name,
            price=prod.price,
            qty=prod.qty
        )
        dB.add(new_product)
        created_products.append(new_product)
        
    dB.commit()
    for new_product in created_products:
        dB.refresh(new_product)
        
    if created_products:
        last_product = created_products[-1]
        return {
            "id": last_product.id,
            "name": last_product.name,
            "price": last_product.price,
            "qty": last_product.qty,
            "message": "Product created successfully..."
        }
    return {"message": "No product created"}

# Get product by id
@app.get("/product/{product_id}", dependencies=[Depends(get_current_admin)])
def get_product_by_id(product_id: int, dB: Session = Depends(get_db)):
    product = dB.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail='Product not found!')
    return product
    
# Get all product data (Paginated & Searchable)
@app.get("/allproduct", dependencies=[Depends(get_current_admin)])
def get_all_product(page: int = 1, limit: int = 10, search: str = None, dB: Session = Depends(get_db)):
    query = dB.query(Product)
    if search:
        query = query.filter(Product.name.like(f"%{search}%"))
        
    total = query.count()
    offset = (page - 1) * limit
    products = query.offset(offset).limit(limit).all()
    
    return {
        "items": [{
            "id": p.id,
            "name": p.name,
            "price": p.price,
            "qty": p.qty
        } for p in products],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit if total > 0 else 1
    }

# Update product data by id
@app.put("/update-product/{product_id}", dependencies=[Depends(get_current_admin)])
def update_product_by_id(product_id: int, product: product_validate, dB: Session = Depends(get_db)):
    existing_product = dB.query(Product).filter(Product.id == product_id).first()
    if not existing_product:
        raise HTTPException(status_code=404, detail='Product not found!')
    
    existing_product.name = product.name
    existing_product.price = product.price
    existing_product.qty = product.qty
    
    dB.commit()
    dB.refresh(existing_product)
    
    return {"message": "Product updated successfully..."}

# delete product data by id
@app.delete("/delete-product/{product_id}", dependencies=[Depends(get_current_admin)])
def delete_product(product_id: int, dB: Session = Depends(get_db)):
    product = dB.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found!")

    invoice_item_exist = dB.query(InvoiceItem).filter(InvoiceItem.product_id == product_id).first()
    if invoice_item_exist:
        raise HTTPException(status_code=400, detail="Product already used in invoices. Cannot delete.")

    dB.delete(product)
    dB.commit()
    return {"message": "Product deleted successfully..."}

# ***************************  Invoice API's  ***************************
# create invoice data
@app.post("/invoice/create", dependencies=[Depends(get_current_admin)])
def create_invoice(invoice_data: list[invoice_validate], dB: Session = Depends(get_db)):
    created_invoices = []
    
    for inv in invoice_data:
        customer_id_exist = dB.query(Customer).filter(Customer.id == inv.customer_id).first()
        if not customer_id_exist:
            raise HTTPException(status_code=404, detail="Customer ID not found!")
            
        new_invoice = Invoice(
            customer_id=inv.customer_id,
            total_amount=0.0
        )
        dB.add(new_invoice)
        created_invoices.append(new_invoice)
        
    dB.commit()
    for new_invoice in created_invoices:
        dB.refresh(new_invoice)
    
    if created_invoices:
        return {
            "id": created_invoices[-1].id,
            "message": "Invoice created successfully..."
        }
    return {"message": "No invoice created"}

# Get invoice data by id (Detailed with items and customer name)
@app.get("/invoice/{invoice_id}", dependencies=[Depends(get_current_admin)])
def get_invoice_by_id(invoice_id: int, dB: Session = Depends(get_db)):
    invoice = dB.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail='Invoice not found!')
        
    cust_name = "Deleted Customer"
    cust_email = ""
    if invoice.customer:
        cust_name = invoice.customer.name
        cust_email = invoice.customer.email
        
    items = dB.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice_id).all()
    items_list = []
    for item in items:
        prod_name = "Deleted Product"
        prod_price = 0.0
        if item.product:
            prod_name = item.product.name
            prod_price = item.product.price
            
        items_list.append({
            "id": item.id,
            "product_id": item.product_id,
            "product_name": prod_name,
            "price": prod_price,
            "qty": item.qty,
            "subtotal": item.subtotal
        })
        
    return {
        "id": invoice.id,
        "customer_id": invoice.customer_id,
        "customer_name": cust_name,
        "customer_email": cust_email,
        "total_amount": invoice.total_amount,
        "items": items_list
    }

# Get all invoice data (Paginated)
@app.get("/allinvoice", dependencies=[Depends(get_current_admin)])
def get_all_invoice(page: int = 1, limit: int = 10, dB: Session = Depends(get_db)):
    query = dB.query(Invoice)
    total = query.count()
    offset = (page - 1) * limit
    invoices = query.offset(offset).limit(limit).all()
    
    items_list = []
    for inv in invoices:
        cust_name = "Deleted Customer"
        cust_email = ""
        if inv.customer:
            cust_name = inv.customer.name
            cust_email = inv.customer.email
            
        items_list.append({
            "id": inv.id,
            "customer_id": inv.customer_id,
            "customer_name": cust_name,
            "customer_email": cust_email,
            "total_amount": inv.total_amount
        })
        
    return {
        "items": items_list,
        "total": total, 
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit if total > 0 else 1
    }

# Update invoice data by id
@app.put("/update-invoice/{invoice_id}", dependencies=[Depends(get_current_admin)])
def update_invoice_by_id(invoice_id: int, invoice: invoice_validate, dB: Session = Depends(get_db)):
    existing_invoice = dB.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not existing_invoice:
        raise HTTPException(status_code=404, detail="Invoice not found!")

    customer_exist = dB.query(Customer).filter(Customer.id == invoice.customer_id).first()
    if not customer_exist:
        raise HTTPException(status_code=404, detail="Customer not found!")

    existing_invoice.customer_id = invoice.customer_id
    dB.commit()
    dB.refresh(existing_invoice)
    return {"message": "Invoice updated successfully..."}
    
# delete invoice data by id
@app.delete("/delete-invoice/{invoice_id}", dependencies=[Depends(get_current_admin)])
def delete_invoice(invoice_id: int, dB: Session = Depends(get_db)):
    invoice = dB.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found!")

    invoice_items = dB.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice_id).all()
    for item in invoice_items:
        product = dB.query(Product).filter(Product.id == item.product_id).first()
        if product:
            product.qty += item.qty
        dB.delete(item)

    dB.delete(invoice)
    dB.commit()
    return {"message": "Invoice deleted successfully..."}
    
# **************** Invoice item API ****************

# create invoice item data
@app.post("/invoice-item/create", dependencies=[Depends(get_current_admin)])
def create_invoice_item(item: list[invoice_item_validate], dB: Session = Depends(get_db)):
    created_invoice_item = []
    
    for it in item:
        invoice_id_exist = dB.query(Invoice).filter(Invoice.id == it.invoice_id).first()
        if not invoice_id_exist:
            raise HTTPException(status_code=404, detail="Invoice ID not found!")
        
        product_id_exist = dB.query(Product).filter(Product.id == it.product_id).first()
        if not product_id_exist:
            raise HTTPException(status_code=404, detail="Product ID not found!")
    
        if it.qty > product_id_exist.qty:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for product '{product_id_exist.name}'!")
            
        subtotal = it.qty * product_id_exist.price
    
        new_invoice_item = InvoiceItem(
            invoice_id=it.invoice_id,
            product_id=it.product_id,
            qty=it.qty,
            subtotal=subtotal
        )
        
        invoice_id_exist.total_amount = (invoice_id_exist.total_amount or 0) + subtotal
        product_id_exist.qty -= it.qty
        
        dB.add(new_invoice_item)
        created_invoice_item.append(new_invoice_item)
    
    dB.commit()
    response_items = []
    for new_invoice_item in created_invoice_item:
        dB.refresh(new_invoice_item)
        response_items.append({
            "id": new_invoice_item.id,
            "invoice_id": new_invoice_item.invoice_id,
            "product_id": new_invoice_item.product_id,
            "qty": new_invoice_item.qty,
            "subtotal": new_invoice_item.subtotal,
            "message": "Invoice item created successfully..."
        })
        
    return response_items

# get invoice item by id
@app.get("/invoice-item/{item_id}", dependencies=[Depends(get_current_admin)])
def get_item_by_id(item_id: int, dB: Session = Depends(get_db)):
    invoice_item = dB.query(InvoiceItem).filter(InvoiceItem.id == item_id).first()
    if not invoice_item:
        raise HTTPException(status_code=404, detail='Invoice item not found!')
    return invoice_item

# get all invoice item data (Paginated)
@app.get("/allinvoice-item", dependencies=[Depends(get_current_admin)])
def get_all_invoice_item(page: int = 1, limit: int = 10, dB: Session = Depends(get_db)):
    query = dB.query(InvoiceItem)
    total = query.count()
    offset = (page - 1) * limit
    items = query.offset(offset).limit(limit).all()
    
    return {
        "items": [{
            "id": item.id,
            "invoice_id": item.invoice_id,
            "product_id": item.product_id,
            "qty": item.qty,
            "subtotal": item.subtotal
        } for item in items],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit if total > 0 else 1
    }

# update invoice item data by id
@app.put("/update-invoice-item/{item_id}", dependencies=[Depends(get_current_admin)])
def update_invoice_item_by_id(item_id: int, item: invoice_item_validate, dB: Session = Depends(get_db)):
    existing_invoice_item = dB.query(InvoiceItem).filter(InvoiceItem.id == item_id).first()
    if not existing_invoice_item:
        raise HTTPException(status_code=404, detail='Invoice item not found!')
    
    product_id = dB.query(Product).filter(Product.id == existing_invoice_item.product_id).first()
    if not product_id:
        raise HTTPException(status_code=404, detail='Product not found!')
        
    invoice = dB.query(Invoice).filter(Invoice.id == existing_invoice_item.invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail='Invoice not found!')
    
    old_qty = existing_invoice_item.qty
    new_qty = item.qty
    qty_difference = new_qty - old_qty
    
    if qty_difference > product_id.qty:
        raise HTTPException(status_code=400, detail="Insufficient product quantity!")
    
    product_id.qty -= qty_difference
    old_subtotal = existing_invoice_item.subtotal
    new_subtotal = new_qty * product_id.price
    
    existing_invoice_item.qty = new_qty
    existing_invoice_item.subtotal = new_subtotal
    invoice.total_amount = (invoice.total_amount or 0) - old_subtotal + new_subtotal
    
    dB.commit()
    dB.refresh(existing_invoice_item)
    
    return {
        "id": existing_invoice_item.id,
        "invoice_id": existing_invoice_item.invoice_id,
        "product_id": existing_invoice_item.product_id,
        "qty": existing_invoice_item.qty,
        "subtotal": existing_invoice_item.subtotal,
        "message": "Invoice item updated successfully..."
    }
    
# delete invoice item data by id
@app.delete("/delete-invoice-item/{item_id}", dependencies=[Depends(get_current_admin)])
def delete_invoice_item(item_id: int, dB: Session = Depends(get_db)):
    existing_invoice_item = dB.query(InvoiceItem).filter(InvoiceItem.id == item_id).first()
    if not existing_invoice_item:
        raise HTTPException(status_code=404, detail='Invoice item not found!')
    
    product_id = dB.query(Product).filter(Product.id == existing_invoice_item.product_id).first()
    if not product_id:
        raise HTTPException(status_code=404, detail='Product not found!')
    
    invoice = dB.query(Invoice).filter(Invoice.id == existing_invoice_item.invoice_id).first()
    if not invoice: 
        raise HTTPException(status_code=404, detail='Invoice not found!')
    
    old_qty = existing_invoice_item.qty
    product_id.qty += old_qty
    old_subtotal = existing_invoice_item.subtotal
    invoice.total_amount = (invoice.total_amount or 0) - old_subtotal
    
    dB.delete(existing_invoice_item)
    dB.commit()
    return {"message": "Invoice item deleted successfully..."}

# **************** PDF Download Endpoint ****************
@app.get("/invoice/{invoice_id}/download")
def download_invoice_pdf(invoice_id: int, token: str = None, credentials: HTTPAuthorizationCredentials = Depends(security), dB: Session = Depends(get_db)):
    # Support token in query string or headers
    auth_token = None
    if credentials:
        auth_token = credentials.credentials
    elif token:
        auth_token = token
        
    if not auth_token or auth_token not in active_sessions:
        raise HTTPException(status_code=401, detail="Session expired or invalid token")
        
    invoice = dB.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found!")
        
    cust_name = "Deleted Customer"
    cust_email = ""
    if invoice.customer:
        cust_name = invoice.customer.name
        cust_email = invoice.customer.email
        
    items = dB.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice_id).all()
    items_list = []
    for item in items:
        prod_name = "Deleted Product"
        prod_price = 0.0
        if item.product:
            prod_name = item.product.name
            prod_price = item.product.price
            
        items_list.append({
            "product_name": prod_name,
            "price": prod_price,
            "qty": item.qty,
            "subtotal": item.subtotal
        })
        
    pdf_buffer = generate_invoice_pdf(
        invoice_id=invoice.id,
        customer_name=cust_name,
        customer_email=cust_email,
        items=items_list,
        total_amount=invoice.total_amount
    )
    
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=invoice_{invoice_id}.pdf"
        }
    )