// Global States
let authToken = localStorage.getItem('token') || '';
let activeTab = 'dashboard';
let customersData = { items: [], total: 0, page: 1, pages: 1 };
let productsData = { items: [], total: 0, page: 1, pages: 1 };
let invoicesData = { items: [], total: 0, page: 1, pages: 1 };

let customerPage = 1;
let productPage = 1;
let invoicePage = 1;

let customerSearch = '';
let productSearch = '';

// In-Memory product list for invoice item builder dropdowns
let allProductsList = [];

// DOMContentLoaded
document.addEventListener('DOMContentLoaded', () => {
    // Initialize Theme
    initTheme();

    // Lucide Icons initialization
    lucide.createIcons();

    // Check Authentication State
    checkAuthState();

    // Tab Navigation Event listeners
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const tabName = item.getAttribute('data-tab');
            switchTab(tabName);
        });
    });

    // Theme Toggle
    document.getElementById('theme-toggle').addEventListener('click', toggleTheme);

    // Logout Button
    document.getElementById('logout-btn').addEventListener('click', handleLogoutClick);

    // Login Form
    document.getElementById('login-form').addEventListener('submit', handleLoginSubmit);

    // Search Box Handlers (with simple debounce)
    let custSearchTimeout;
    document.getElementById('customer-search-input').addEventListener('input', (e) => {
        clearTimeout(custSearchTimeout);
        customerSearch = e.target.value;
        custSearchTimeout = setTimeout(() => {
            customerPage = 1;
            loadCustomers();
        }, 300);
    });

    let prodSearchTimeout;
    document.getElementById('product-search-input').addEventListener('input', (e) => {
        clearTimeout(prodSearchTimeout);
        productSearch = e.target.value;
        prodSearchTimeout = setTimeout(() => {
            productPage = 1;
            loadProducts();
        }, 300);
    });

    // Forms Submissions
    document.getElementById('customer-form').addEventListener('submit', handleCustomerSubmit);
    document.getElementById('product-form').addEventListener('submit', handleProductSubmit);
    document.getElementById('create-invoice-form').addEventListener('submit', handleInvoiceSubmit);
});

/* ==========================================================================
   AUTHENTICATION WRAPPERS & HANDLERS
   ========================================================================== */
function checkAuthState() {
    const loginScreen = document.getElementById('login-screen');
    if (!authToken) {
        loginScreen.classList.add('active');
    } else {
        loginScreen.classList.remove('active');
        loadDashboard();
    }
}

// Wrapper for all fetch requests to inject authentication headers
function authFetch(url, options = {}) {
    options.headers = options.headers || {};
    if (authToken) {
        options.headers['Authorization'] = `Bearer ${authToken}`;
    }
    return fetch(url, options).then(async res => {
        if (res.status === 401) {
            handleClientLogout();
            throw new Error('Unauthorized session. Please log in.');
        }
        return res;
    });
}

function handleLoginSubmit(e) {
    e.preventDefault();
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;
    const submitBtn = document.getElementById('login-submit-btn');
    
    submitBtn.disabled = true;
    submitBtn.innerHTML = 'Signing In...';
    
    fetch('/admin/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
    })
    .then(res => {
        if (!res.ok) throw new Error('Invalid username or password');
        return res.json();
    })
    .then(data => {
        authToken = data.token;
        localStorage.setItem('token', authToken);
        showToast('Successfully signed in!');
        document.getElementById('login-screen').classList.remove('active');
        loadDashboard();
    })
    .catch(err => {
        showToast(err.message, 'danger');
    })
    .finally(() => {
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i data-lucide="log-in"></i> Sign In';
        lucide.createIcons();
    });
}

function handleClientLogout() {
    authToken = '';
    localStorage.removeItem('token');
    document.getElementById('login-screen').classList.add('active');
    document.getElementById('login-form').reset();
    showToast('Your session has ended', 'warning');
}

function handleLogoutClick() {
    authFetch('/admin/logout', { method: 'POST' })
        .catch(() => {}); // ignore errors, logout client-side regardless
        
    authToken = '';
    localStorage.removeItem('token');
    document.getElementById('login-screen').classList.add('active');
    document.getElementById('login-form').reset();
    showToast('Successfully signed out.');
}

/* ==========================================================================
   THEME MANAGER
   ========================================================================== */
function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeUI(savedTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    updateThemeUI(newTheme);
}

function updateThemeUI(theme) {
    const themeText = document.querySelector('.theme-text');
    if (theme === 'dark') {
        themeText.textContent = 'Light Mode';
    } else {
        themeText.textContent = 'Dark Mode';
    }
}

/* ==========================================================================
   ROUTING & TABS
   ========================================================================== */
function switchTab(tabName) {
    activeTab = tabName;
    
    // Update Sidebar Navigation highlights
    document.querySelectorAll('.nav-item').forEach(item => {
        if (item.getAttribute('data-tab') === tabName) {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });

    // Update Tab Content Panels
    document.querySelectorAll('.tab-panel').forEach(panel => {
        if (panel.id === `tab-${tabName}`) {
            panel.classList.add('active');
        } else {
            panel.classList.remove('active');
        }
    });

    // Set Topbar title
    const formattedTitle = tabName.charAt(0).toUpperCase() + tabName.slice(1);
    document.getElementById('page-title').textContent = formattedTitle;

    // Load corresponding data
    if (tabName === 'dashboard') loadDashboard();
    else if (tabName === 'invoices') loadInvoices();
    else if (tabName === 'customers') loadCustomers();
    else if (tabName === 'products') loadProducts();
}

/* ==========================================================================
   TOAST SYSTEM
   ========================================================================== */
function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    let iconName = 'check-circle';
    if (type === 'danger') iconName = 'alert-triangle';
    if (type === 'warning') iconName = 'alert-circle';
    
    toast.innerHTML = `
        <i data-lucide="${iconName}" class="toast-icon"></i>
        <div class="toast-message">${message}</div>
    `;
    
    container.appendChild(toast);
    lucide.createIcons({ attrs: { class: 'toast-icon' } });
    
    // Auto-remove toast
    setTimeout(() => {
        toast.classList.add('hide');
        setTimeout(() => toast.remove(), 250);
    }, 4000);
}

/* ==========================================================================
   MODAL WINDOWS CONTROLLER
   ========================================================================== */
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    modal.classList.add('open');
    
    // Custom logic per modal opening
    if (modalId === 'modal-invoice') {
        // Reset and populate choices
        document.getElementById('create-invoice-form').reset();
        document.getElementById('invoice-items-rows').innerHTML = '';
        document.getElementById('invoice-builder-total').textContent = '$0.00';
        populateInvoiceCustomersDropdown();
        // Load products into list then add initial item row
        authFetch('/allproduct?limit=100')
            .then(res => res.json())
            .then(data => {
                allProductsList = data.items || [];
                addInvoiceItemRow();
            })
            .catch(() => {});
    } else if (modalId === 'modal-customer') {
        if (!document.getElementById('edit-customer-id').value) {
            document.getElementById('customer-modal-title').textContent = 'Add Customer';
            document.getElementById('customer-form').reset();
        }
    } else if (modalId === 'modal-product') {
        if (!document.getElementById('edit-product-id').value) {
            document.getElementById('product-modal-title').textContent = 'Add Product';
            document.getElementById('product-form').reset();
        }
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    modal.classList.remove('open');
    
    if (modalId === 'modal-customer') {
        document.getElementById('edit-customer-id').value = '';
    } else if (modalId === 'modal-product') {
        document.getElementById('edit-product-id').value = '';
    }
}

/* ==========================================================================
   DASHBOARD LOGIC
   ========================================================================== */
async function loadDashboard() {
    if (!authToken) return;
    try {
        const custRes = await authFetch('/allcustomer?limit=1');
        const custData = await custRes.json();
        
        const prodRes = await authFetch('/allproduct?limit=1');
        const prodData = await prodRes.json();
        
        const invRes = await authFetch('/allinvoice?limit=100');
        const invData = await invRes.json();
        
        document.getElementById('dash-total-customers').textContent = custData.total || 0;
        document.getElementById('dash-total-products').textContent = prodData.total || 0;
        document.getElementById('dash-total-invoices').textContent = invData.total || 0;
        
        const revenue = (invData.items || []).reduce((acc, curr) => acc + (curr.total_amount || 0), 0);
        document.getElementById('dash-total-revenue').textContent = `$${revenue.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
        
        const recentTbody = document.getElementById('dash-recent-invoices');
        recentTbody.innerHTML = '';
        
        const recentItems = (invData.items || []).slice(0, 5);
        if (recentItems.length === 0) {
            recentTbody.innerHTML = '<tr><td colspan="4" class="text-muted text-center">No invoices found</td></tr>';
            return;
        }
        
        recentItems.forEach(inv => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>#INV-${inv.id.toString().padStart(5, '0')}</td>
                <td>
                    <div style="font-weight: 500;">${inv.customer_name}</div>
                    <div style="font-size: 12px;" class="text-muted">${inv.customer_email}</div>
                </td>
                <td><strong>$${(inv.total_amount || 0).toFixed(2)}</strong></td>
                <td>
                    <button class="btn btn-secondary btn-sm btn-icon" onclick="viewInvoiceDetails(${inv.id})" title="View Details">
                        <i data-lucide="eye" style="width:14px; height:14px;"></i>
                    </button>
                </td>
            `;
            recentTbody.appendChild(tr);
        });
        
        lucide.createIcons();
    } catch (err) {
        console.error(err);
    }
}

/* ==========================================================================
   CUSTOMERS CONTROLLER
   ========================================================================== */
function loadCustomers() {
    if (!authToken) return;
    const url = `/allcustomer?page=${customerPage}&limit=10&search=${encodeURIComponent(customerSearch)}`;
    authFetch(url)
        .then(res => res.json())
        .then(data => {
            customersData = data;
            renderCustomersTable();
        })
        .catch(err => {});
}

function renderCustomersTable() {
    const tbody = document.getElementById('customers-table-body');
    tbody.innerHTML = '';
    
    if (!customersData.items || customersData.items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No customers found</td></tr>';
        document.getElementById('customers-pagination').innerHTML = '';
        return;
    }
    
    customersData.items.forEach(c => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>#${c.id}</td>
            <td style="font-weight:500;">${c.name}</td>
            <td>${c.email}</td>
            <td class="actions-cell">
                <button class="btn btn-secondary btn-sm btn-icon" onclick="editCustomer(${c.id}, '${c.name}', '${c.email}')">
                    <i data-lucide="edit-3"></i>
                </button>
                <button class="btn btn-danger btn-sm btn-icon" onclick="deleteCustomer(${c.id})">
                    <i data-lucide="trash-2"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
    
    lucide.createIcons();
    renderPagination('customers-pagination', customersData, (newPage) => {
        customerPage = newPage;
        loadCustomers();
    });
}

function handleCustomerSubmit(e) {
    e.preventDefault();
    const customerId = document.getElementById('edit-customer-id').value;
    const name = document.getElementById('customer-name').value;
    const email = document.getElementById('customer-email').value;
    
    const payload = { name, email };
    
    if (customerId) {
        authFetch(`/update_customer/${customerId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        })
        .then(res => {
            if (!res.ok) throw new Error('Update failed');
            return res.json();
        })
        .then(data => {
            showToast('Customer updated successfully');
            closeModal('modal-customer');
            loadCustomers();
        })
        .catch(err => showToast(err.message || 'Failed to update customer', 'danger'));
    } else {
        authFetch('/customer/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify([payload])
        })
        .then(res => {
            if (!res.ok) throw new Error('Creation failed');
            return res.json();
        })
        .then(data => {
            showToast('Customer created successfully');
            closeModal('modal-customer');
            loadCustomers();
        })
        .catch(err => showToast('Failed to create customer. Email may already exist.', 'danger'));
    }
}

function editCustomer(id, name, email) {
    document.getElementById('edit-customer-id').value = id;
    document.getElementById('customer-name').value = name;
    document.getElementById('customer-email').value = email;
    document.getElementById('customer-modal-title').textContent = 'Edit Customer';
    openModal('modal-customer');
}

function deleteCustomer(id) {
    if (!confirm('Are you sure you want to delete this customer?')) return;
    
    authFetch(`/delete_customer/${id}`, { method: 'DELETE' })
        .then(res => {
            if (!res.ok) {
                return res.json().then(d => { throw new Error(d.detail || 'Delete failed') });
            }
            return res.json();
        })
        .then(() => {
            showToast('Customer deleted successfully');
            loadCustomers();
        })
        .catch(err => showToast(err.message, 'danger'));
}

/* ==========================================================================
   PRODUCTS CONTROLLER
   ========================================================================== */
function loadProducts() {
    if (!authToken) return;
    const url = `/allproduct?page=${productPage}&limit=10&search=${encodeURIComponent(productSearch)}`;
    authFetch(url)
        .then(res => res.json())
        .then(data => {
            productsData = data;
            renderProductsTable();
        })
        .catch(err => {});
}

function renderProductsTable() {
    const tbody = document.getElementById('products-table-body');
    tbody.innerHTML = '';
    
    if (!productsData.items || productsData.items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">No products found</td></tr>';
        document.getElementById('products-pagination').innerHTML = '';
        return;
    }
    
    productsData.items.forEach(p => {
        let badgeClass = 'badge-success';
        let statusText = 'In Stock';
        if (p.qty <= 0) {
            badgeClass = 'badge-danger';
            statusText = 'Out of Stock';
        } else if (p.qty <= 5) {
            badgeClass = 'badge-warning';
            statusText = 'Low Stock';
        }
        
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>#${p.id}</td>
            <td style="font-weight:500;">${p.name}</td>
            <td>$${p.price.toFixed(2)}</td>
            <td>${p.qty}</td>
            <td><span class="badge ${badgeClass}">${statusText}</span></td>
            <td class="actions-cell">
                <button class="btn btn-secondary btn-sm btn-icon" onclick="editProduct(${p.id}, '${p.name.replace(/'/g, "\\'")}', ${p.price}, ${p.qty})">
                    <i data-lucide="edit-3"></i>
                </button>
                <button class="btn btn-danger btn-sm btn-icon" onclick="deleteProduct(${p.id})">
                    <i data-lucide="trash-2"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
    
    lucide.createIcons();
    renderPagination('products-pagination', productsData, (newPage) => {
        productPage = newPage;
        loadProducts();
    });
}

function handleProductSubmit(e) {
    e.preventDefault();
    const productId = document.getElementById('edit-product-id').value;
    const name = document.getElementById('product-name').value;
    const price = parseFloat(document.getElementById('product-price').value);
    const qty = parseInt(document.getElementById('product-qty').value);
    
    const payload = { name, price, qty };
    
    if (productId) {
        authFetch(`/update-product/${productId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        })
        .then(res => {
            if (!res.ok) throw new Error('Update failed');
            return res.json();
        })
        .then(() => {
            showToast('Product updated successfully');
            closeModal('modal-product');
            loadProducts();
        })
        .catch(err => showToast(err.message || 'Failed to update product', 'danger'));
    } else {
        authFetch('/product/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify([payload])
        })
        .then(res => {
            if (!res.ok) throw new Error('Creation failed');
            return res.json();
        })
        .then(() => {
            showToast('Product created successfully');
            closeModal('modal-product');
            loadProducts();
        })
        .catch(err => showToast('Failed to create product', 'danger'));
    }
}

function editProduct(id, name, price, qty) {
    document.getElementById('edit-product-id').value = id;
    document.getElementById('product-name').value = name;
    document.getElementById('product-price').value = price;
    document.getElementById('product-qty').value = qty;
    document.getElementById('product-modal-title').textContent = 'Edit Product';
    openModal('modal-product');
}

function deleteProduct(id) {
    if (!confirm('Are you sure you want to delete this product?')) return;
    
    authFetch(`/delete-product/${id}`, { method: 'DELETE' })
        .then(res => {
            if (!res.ok) {
                return res.json().then(d => { throw new Error(d.detail || 'Delete failed') });
            }
            return res.json();
        })
        .then(() => {
            showToast('Product deleted successfully');
            loadProducts();
        })
        .catch(err => showToast(err.message, 'danger'));
}

/* ==========================================================================
   INVOICES CONTROLLER
   ========================================================================== */
function loadInvoices() {
    if (!authToken) return;
    authFetch(`/allinvoice?page=${invoicePage}&limit=10`)
        .then(res => res.json())
        .then(data => {
            invoicesData = data;
            renderInvoicesTable();
        })
        .catch(err => {});
}

function renderInvoicesTable() {
    const tbody = document.getElementById('invoices-table-body');
    tbody.innerHTML = '';
    
    if (!invoicesData.items || invoicesData.items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No invoices found</td></tr>';
        document.getElementById('invoices-pagination').innerHTML = '';
        return;
    }
    
    invoicesData.items.forEach(inv => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>#INV-${inv.id.toString().padStart(5, '0')}</td>
            <td style="font-weight:500;">${inv.customer_name}</td>
            <td>${inv.customer_email}</td>
            <td><strong>$${(inv.total_amount || 0).toFixed(2)}</strong></td>
            <td class="actions-cell">
                <button class="btn btn-secondary btn-sm btn-icon" onclick="viewInvoiceDetails(${inv.id})" title="View Details">
                    <i data-lucide="eye"></i>
                </button>
                <button class="btn btn-secondary btn-sm btn-icon" onclick="downloadInvoicePDF(${inv.id})" title="Download PDF">
                    <i data-lucide="download"></i>
                </button>
                <button class="btn btn-danger btn-sm btn-icon" onclick="deleteInvoice(${inv.id})" title="Delete Invoice">
                    <i data-lucide="trash-2"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
    
    lucide.createIcons();
    renderPagination('invoices-pagination', invoicesData, (newPage) => {
        invoicePage = newPage;
        loadInvoices();
    });
}

function populateInvoiceCustomersDropdown() {
    authFetch('/allcustomer?limit=100')
        .then(res => res.json())
        .then(data => {
            const select = document.getElementById('inv-customer-select');
            select.innerHTML = '<option value="">-- Choose a Customer --</option>';
            (data.items || []).forEach(cust => {
                const opt = document.createElement('option');
                opt.value = cust.id;
                opt.textContent = `${cust.name} (${cust.email})`;
                select.appendChild(opt);
            });
        })
        .catch(() => {});
}

/* Dynamic line items in builder modal */
function addInvoiceItemRow() {
    const container = document.getElementById('invoice-items-rows');
    const rowIndex = container.children.length;
    
    const rowDiv = document.createElement('div');
    rowDiv.className = 'item-builder-row';
    rowDiv.id = `inv-item-row-${rowIndex}`;
    
    let productOptionsHTML = '<option value="">Select Item</option>';
    allProductsList.forEach(p => {
        productOptionsHTML += `<option value="${p.id}" data-price="${p.price}" data-stock="${p.qty}">${p.name} ($${p.price.toFixed(2)})</option>`;
    });
    
    rowDiv.innerHTML = `
        <select class="inv-row-product-select" onchange="calculateInvoiceBuilderRowTotal(${rowIndex})" required>
            ${productOptionsHTML}
        </select>
        <input type="number" class="inv-row-qty-input" min="1" placeholder="Qty" oninput="calculateInvoiceBuilderRowTotal(${rowIndex})" required>
        <span style="font-size:11px; color:var(--text-muted);" class="inv-row-stock-info">Stock: -</span>
        <span class="item-row-subtotal">$0.00</span>
        <button type="button" class="btn btn-danger btn-sm btn-icon" onclick="removeInvoiceItemRow(${rowIndex})" style="padding:6px;">
            <i data-lucide="x" style="width:12px; height:12px;"></i>
        </button>
    `;
    
    container.appendChild(rowDiv);
    lucide.createIcons();
}

function removeInvoiceItemRow(index) {
    const row = document.getElementById(`inv-item-row-${index}`);
    if (row) {
        row.remove();
        recalculateInvoiceBuilderGrandTotal();
    }
}

function calculateInvoiceBuilderRowTotal(index) {
    const row = document.getElementById(`inv-item-row-${index}`);
    if (!row) return;
    
    const select = row.querySelector('.inv-row-product-select');
    const qtyInput = row.querySelector('.inv-row-qty-input');
    const subtotalSpan = row.querySelector('.item-row-subtotal');
    const stockSpan = row.querySelector('.inv-row-stock-info');
    
    const selectedOpt = select.options[select.selectedIndex];
    
    if (selectedOpt && selectedOpt.value) {
        const price = parseFloat(selectedOpt.getAttribute('data-price'));
        const stock = parseInt(selectedOpt.getAttribute('data-stock'));
        const qty = parseInt(qtyInput.value) || 0;
        
        stockSpan.textContent = `Stock: ${stock}`;
        
        if (qty > stock) {
            qtyInput.classList.add('error');
            stockSpan.style.color = 'var(--danger)';
        } else {
            qtyInput.classList.remove('error');
            stockSpan.style.color = 'var(--text-muted)';
        }
        
        const subtotal = price * qty;
        subtotalSpan.textContent = `$${subtotal.toFixed(2)}`;
    } else {
        stockSpan.textContent = 'Stock: -';
        subtotalSpan.textContent = '$0.00';
    }
    
    recalculateInvoiceBuilderGrandTotal();
}

function recalculateInvoiceBuilderGrandTotal() {
    let grandTotal = 0;
    document.querySelectorAll('.item-builder-row').forEach(row => {
        const select = row.querySelector('.inv-row-product-select');
        const qtyInput = row.querySelector('.inv-row-qty-input');
        const selectedOpt = select.options[select.selectedIndex];
        
        if (selectedOpt && selectedOpt.value) {
            const price = parseFloat(selectedOpt.getAttribute('data-price'));
            const qty = parseInt(qtyInput.value) || 0;
            grandTotal += price * qty;
        }
    });
    
    document.getElementById('invoice-builder-total').textContent = `$${grandTotal.toFixed(2)}`;
}

async function handleInvoiceSubmit(e) {
    e.preventDefault();
    const customerId = parseInt(document.getElementById('inv-customer-select').value);
    
    const rows = document.querySelectorAll('.item-builder-row');
    if (rows.length === 0) {
        showToast('Please add at least one line item.', 'warning');
        return;
    }
    
    let itemsPayload = [];
    let stockValid = true;
    
    rows.forEach(row => {
        const select = row.querySelector('.inv-row-product-select');
        const qtyInput = row.querySelector('.inv-row-qty-input');
        const selectedOpt = select.options[select.selectedIndex];
        
        if (selectedOpt && selectedOpt.value) {
            const prodId = parseInt(selectedOpt.value);
            const qty = parseInt(qtyInput.value) || 0;
            const stock = parseInt(selectedOpt.getAttribute('data-stock'));
            
            if (qty > stock) {
                stockValid = false;
            }
            
            itemsPayload.push({
                invoice_id: 0,
                product_id: prodId,
                qty: qty
            });
        }
    });
    
    if (!stockValid) {
        showToast('One or more items exceed remaining stock quantity.', 'danger');
        return;
    }
    
    try {
        const invoicePayload = [{ customer_id: customerId, total_amount: 0.0 }];
        const invRes = await authFetch('/invoice/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(invoicePayload)
        });
        
        if (!invRes.ok) throw new Error('Failed to create base invoice');
        const invData = await invRes.json();
        const createdInvoiceId = invData.id;
        
        itemsPayload = itemsPayload.map(it => ({ ...it, invoice_id: createdInvoiceId }));
        const itemsRes = await authFetch('/invoice-item/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(itemsPayload)
        });
        
        if (!itemsRes.ok) {
            const errDetail = await itemsRes.json();
            throw new Error(errDetail.detail || 'Failed to create invoice items');
        }
        
        showToast('Invoice created successfully');
        closeModal('modal-invoice');
        
        if (activeTab === 'dashboard') loadDashboard();
        else loadInvoices();
        
    } catch (err) {
        showToast(err.message, 'danger');
    }
}

function viewInvoiceDetails(id) {
    authFetch(`/invoice/${id}`)
        .then(res => res.json())
        .then(invoice => {
            document.getElementById('detail-invoice-id').textContent = `Invoice Details - #INV-${invoice.id.toString().padStart(5, '0')}`;
            document.getElementById('detail-customer-name').textContent = invoice.customer_name;
            document.getElementById('detail-customer-email').textContent = invoice.customer_email;
            document.getElementById('detail-grand-total').textContent = `$${invoice.total_amount.toFixed(2)}`;
            
            const tbody = document.getElementById('detail-items-tbody');
            tbody.innerHTML = '';
            
            if (!invoice.items || invoice.items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No items in this invoice.</td></tr>';
            } else {
                invoice.items.forEach(it => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td style="font-weight: 500;">${it.product_name}</td>
                        <td>$${it.price.toFixed(2)}</td>
                        <td>${it.qty}</td>
                        <td class="text-right"><strong>$${it.subtotal.toFixed(2)}</strong></td>
                    `;
                    tbody.appendChild(tr);
                });
            }
            
            document.getElementById('detail-download-pdf-btn').onclick = () => downloadInvoicePDF(invoice.id);
            
            openModal('modal-invoice-details');
        })
        .catch(err => showToast(err.message || 'Failed to fetch invoice details', 'danger'));
}

function downloadInvoicePDF(id) {
    showToast('Preparing PDF download...', 'warning');
    
    // Direct stream download via browser navigation, appending token for authentication
    window.location.href = `/invoice/${id}/download?token=${encodeURIComponent(authToken)}`;
}

function deleteInvoice(id) {
    if (!confirm('Are you sure you want to delete this invoice? This action will refund stock quantities.')) return;
    
    authFetch(`/delete-invoice/${id}`, { method: 'DELETE' })
        .then(res => {
            if (!res.ok) throw new Error('Failed to delete invoice');
            return res.json();
        })
        .then(() => {
            showToast('Invoice deleted successfully');
            if (activeTab === 'dashboard') loadDashboard();
            else loadInvoices();
        })
        .catch(err => showToast(err.message, 'danger'));
}

/* ==========================================================================
   PAGINATION WIDGET BUILDER
   ========================================================================== */
function renderPagination(containerId, data, onPageClick) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';
    
    if (!data || data.pages <= 1) return;
    
    const total = data.total;
    const limit = data.limit;
    const page = data.page;
    const pages = data.pages;
    
    const startItem = (page - 1) * limit + 1;
    const endItem = Math.min(page * limit, total);
    
    const infoSpan = document.createElement('span');
    infoSpan.className = 'pagination-info';
    infoSpan.textContent = `Showing ${startItem} to ${endItem} of ${total} entries`;
    container.appendChild(infoSpan);
    
    const controlsDiv = document.createElement('div');
    controlsDiv.className = 'pagination-controls';
    
    // Prev button
    const prevBtn = document.createElement('button');
    prevBtn.className = 'page-btn';
    prevBtn.disabled = page === 1;
    prevBtn.innerHTML = '<i data-lucide="chevron-left" style="width:14px; height:14px;"></i>';
    prevBtn.onclick = () => onPageClick(page - 1);
    controlsDiv.appendChild(prevBtn);
    
    // Page index buttons
    for (let i = 1; i <= pages; i++) {
        if (pages > 6 && Math.abs(page - i) > 2 && i !== 1 && i !== pages) {
            if (i === 2 || i === pages - 1) {
                const dots = document.createElement('span');
                dots.textContent = '...';
                dots.style.padding = '0 6px';
                controlsDiv.appendChild(dots);
            }
            continue;
        }
        
        const btn = document.createElement('button');
        btn.className = `page-btn ${i === page ? 'active' : ''}`;
        btn.textContent = i;
        btn.onclick = () => onPageClick(i);
        controlsDiv.appendChild(btn);
    }
    
    // Next button
    const nextBtn = document.createElement('button');
    nextBtn.className = 'page-btn';
    nextBtn.disabled = page === pages;
    nextBtn.innerHTML = '<i data-lucide="chevron-right" style="width:14px; height:14px;"></i>';
    nextBtn.onclick = () => onPageClick(page + 1);
    controlsDiv.appendChild(nextBtn);
    
    container.appendChild(controlsDiv);
    lucide.createIcons();
}
