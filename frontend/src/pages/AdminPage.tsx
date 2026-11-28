import { ArrowRight, Boxes, Check, ChevronDown, CircleDollarSign, ClipboardList, LoaderCircle, LogOut, PackageCheck, Plus, Save, Store, Truck, X } from 'lucide-react'
import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api } from '../lib/api'
import { formatPrice } from '../lib/format'
import type { Category, Product, StoreOrder, StoreOverview } from '../types/api'

type Section = 'overview' | 'products' | 'orders'
type ProductDraft = {
  name: string; brand: string; description: string; category_id: string; price: string; stock: string; sku: string
  image_url: string; image_alt: string; source_url: string; rating: string; specifications: string; is_active: boolean
  is_store_item: boolean
}
type OrderDraft = { status: StoreOrder['status']; payment_status: StoreOrder['payment_status']; delivery_provider: string; tracking_number: string; notes: string; shipping_fee: string }
const emptyProduct: ProductDraft = { name: '', brand: '', description: '', category_id: '', price: '', stock: '0', sku: '', image_url: '', image_alt: '', source_url: '', rating: '0', specifications: '{}', is_active: true, is_store_item: true }
const emptyOrder = { customer_name: '', customer_phone: '', customer_email: '', shipping_address: '', shipping_city: '', shipping_fee: '0', product_id: '', quantity: '1', delivery_provider: '', tracking_number: '', notes: '' }
const statuses: StoreOrder['status'][] = ['new', 'confirmed', 'processing', 'shipped', 'delivered', 'cancelled']

export default function AdminPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [adminEmail, setAdminEmail] = useState('')
  const [authenticated, setAuthenticated] = useState(false)
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [section, setSection] = useState<Section>('overview')
  const [overview, setOverview] = useState<StoreOverview | null>(null)
  const [categories, setCategories] = useState<Category[]>([])
  const [products, setProducts] = useState<Product[]>([])
  const [orders, setOrders] = useState<StoreOrder[]>([])
  const [productDraft, setProductDraft] = useState<ProductDraft>(emptyProduct)
  const [editingProductId, setEditingProductId] = useState<number | null>(null)
  const [productSearch, setProductSearch] = useState('')
  const [orderDrafts, setOrderDrafts] = useState<Record<number, OrderDraft>>({})
  const [newOrder, setNewOrder] = useState(emptyOrder)

  const loadStore = useCallback(async () => {
    const [summary, categoryResponse, productResponse, orderResponse] = await Promise.all([
      api.get<StoreOverview>('/admin/overview'),
      api.get<Category[]>('/categories'),
      api.get<Product[]>('/admin/products?limit=500'),
      api.get<StoreOrder[]>('/admin/orders?limit=200'),
    ])
    setOverview(summary.data)
    setCategories(categoryResponse.data)
    setProducts(productResponse.data)
    setOrders(orderResponse.data)
    setOrderDrafts(Object.fromEntries(orderResponse.data.map((order) => [order.id, {
      status: order.status, payment_status: order.payment_status, delivery_provider: order.delivery_provider ?? '',
      tracking_number: order.tracking_number ?? '', notes: order.notes ?? '', shipping_fee: String(order.shipping_fee),
    }])))
  }, [])

  useEffect(() => {
    api.get<{ email: string }>('/admin/session').then((response) => {
      setAdminEmail(response.data.email)
      setAuthenticated(true)
    }).catch(() => setAuthenticated(false)).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!authenticated) return
    setError('')
    loadStore().catch(() => setError('The store data could not be loaded. Check the backend and database.'))
  }, [authenticated, loadStore])

  async function signIn(event: FormEvent) {
    event.preventDefault(); setWorking(true); setError('')
    try {
      const response = await api.post<{ email: string }>('/admin/login', { email, password })
      setAdminEmail(response.data.email); setAuthenticated(true); setPassword('')
    } catch (reason) {
      setError(axiosMessage(reason, 'Sign-in failed. Check your store manager credentials.'))
    } finally { setWorking(false) }
  }

  async function signOut() {
    try { await api.post('/admin/logout') } catch { /* expired session is already signed out */ }
    setAuthenticated(false); setSection('overview'); setMessage('')
  }

  function editProduct(product: Product) {
    setEditingProductId(product.id)
    setProductDraft({
      name: product.name, brand: product.brand, description: product.description, category_id: String(product.category.id),
      price: String(product.price), stock: String(product.stock), sku: product.sku ?? '', image_url: product.image_url,
      image_alt: product.image_alt ?? '', source_url: product.source_url ?? '', rating: String(product.rating),
      specifications: JSON.stringify(product.specifications, null, 2), is_active: product.is_active !== false, is_store_item: product.is_store_item === true,
    })
    setSection('products')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function saveProduct(event: FormEvent) {
    event.preventDefault(); setWorking(true); setError(''); setMessage('')
    let specifications: Record<string, unknown>
    try {
      specifications = JSON.parse(productDraft.specifications || '{}')
      if (!specifications || Array.isArray(specifications) || typeof specifications !== 'object') throw new Error('Specifications must be a JSON object.')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Specifications must be valid JSON.')
      setWorking(false); return
    }
    const payload = {
      ...productDraft,
      category_id: Number(productDraft.category_id), price: Number(productDraft.price), stock: Number(productDraft.stock),
      rating: Number(productDraft.rating), sku: productDraft.sku || null, image_alt: productDraft.image_alt || null,
      source_url: productDraft.source_url || null, specifications,
    }
    try {
      if (editingProductId) await api.put(`/admin/products/${editingProductId}`, payload)
      else await api.post('/admin/products', payload)
      setProductDraft(emptyProduct); setEditingProductId(null); setMessage(editingProductId ? 'Product updated.' : 'Product added to the store.')
      await loadStore()
    } catch (reason) { setError(axiosMessage(reason, 'Product could not be saved. Check the fields and try again.')) }
    finally { setWorking(false) }
  }

  function cancelProductEdit() { setProductDraft(emptyProduct); setEditingProductId(null); setError('') }

  async function toggleProductActive(product: Product) {
    setWorking(true); setError(''); setMessage('')
    const payload = {
      name: product.name, brand: product.brand, description: product.description, category_id: product.category.id,
      price: Number(product.price), stock: product.stock, sku: product.sku ?? null, image_url: product.image_url,
      image_alt: product.image_alt ?? null, source_url: product.source_url ?? null, rating: product.rating,
      specifications: product.specifications, is_active: product.is_active === false, is_store_item: product.is_store_item === true,
    }
    try {
      await api.put(`/admin/products/${product.id}`, payload)
      setMessage(product.is_active === false ? 'Product is active in the shop.' : 'Product archived; past orders remain intact.')
      await loadStore()
    } catch (reason) { setError(axiosMessage(reason, 'Product status could not be changed.')) }
    finally { setWorking(false) }
  }

  async function recordOrder(event: FormEvent) {
    event.preventDefault(); setWorking(true); setError(''); setMessage('')
    try {
      const response = await api.post<StoreOrder>('/admin/orders', {
        customer_name: newOrder.customer_name, customer_phone: newOrder.customer_phone,
        customer_email: newOrder.customer_email || null, shipping_address: newOrder.shipping_address,
        shipping_city: newOrder.shipping_city, shipping_fee: Number(newOrder.shipping_fee), payment_method: 'cash_on_delivery',
        delivery_provider: newOrder.delivery_provider || null, tracking_number: newOrder.tracking_number || null,
        notes: newOrder.notes || null, items: [{ product_id: Number(newOrder.product_id), quantity: Number(newOrder.quantity) }],
      })
      setNewOrder(emptyOrder); setMessage(`${response.data.order_code} recorded. Inventory has been adjusted.`); await loadStore()
    } catch (reason) { setError(axiosMessage(reason, 'Sale could not be recorded. Check stock and customer details.')) }
    finally { setWorking(false) }
  }

  async function saveOrder(orderId: number) {
    const draft = orderDrafts[orderId]
    if (!draft) return
    setWorking(true); setError(''); setMessage('')
    try {
      await api.patch(`/admin/orders/${orderId}`, { ...draft, shipping_fee: Number(draft.shipping_fee) })
      setMessage('Order, payment, and delivery details updated.')
      await loadStore()
    } catch (reason) { setError(axiosMessage(reason, 'Order could not be updated.')) }
    finally { setWorking(false) }
  }

  const visibleProducts = products.filter((product) => `${product.name} ${product.brand} ${product.sku ?? ''}`.toLowerCase().includes(productSearch.toLowerCase()))

  if (loading) return <div className="page-shell admin-loading"><LoaderCircle className="spin" /> Loading store manager…</div>
  if (!authenticated) return <div className="page-shell admin-login-page"><div className="admin-login-card"><span className="admin-logo"><Store size={20} /></span><span className="eyebrow">PRIVATE STORE AREA</span><h1>Store manager</h1><p>Sign in to manage products, record sales, and track deliveries.</p>{error && <div className="admin-alert" role="alert">{error}</div>}<form onSubmit={signIn} className="admin-form"><label>Email<input autoComplete="username" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label><label>Password<input autoComplete="current-password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label><button className="button button-primary" type="submit" disabled={working}>{working ? <LoaderCircle className="spin" size={16} /> : <ArrowRight size={16} />} Sign in</button></form><small>Set ADMIN_EMAIL, ADMIN_PASSWORD, and ADMIN_SESSION_SECRET in the private backend .env.</small></div></div>

  return <div className="page-shell store-admin-page">
    <div className="admin-heading"><div><span className="eyebrow">SMARTSHOP · STORE OPERATIONS</span><h1>Store manager</h1><p>Signed in as {adminEmail}. Manage your catalog, sales, and deliveries.</p></div><button className="button button-secondary" onClick={signOut}><LogOut size={16} /> Sign out</button></div>
    <div className="admin-tabs" role="tablist" aria-label="Store sections">
      {([['overview', 'Overview', Boxes], ['products', 'Products', Store], ['orders', 'Sales & delivery', Truck]] as const).map(([key, label, Icon]) => <button key={key} role="tab" aria-selected={section === key} className={section === key ? 'active' : ''} onClick={() => { setSection(key); setError(''); setMessage('') }}><Icon size={16} />{label}</button>)}
    </div>
    {error && <div className="admin-alert" role="alert">{error}</div>}{message && <div className="admin-success" role="status"><Check size={16} />{message}</div>}

    {section === 'overview' && overview && <>
      <div className="admin-stat-grid">
        <Stat label="Gross sales" value={formatPrice(overview.gross_sales)} detail="Non-cancelled orders" icon={<CircleDollarSign />} />
        <Stat label="Paid sales" value={formatPrice(overview.paid_sales)} detail="Marked paid manually" icon={<Check />} />
        <Stat label="Open orders" value={String(overview.open_orders)} detail={`${overview.total_orders} total orders`} icon={<ClipboardList />} />
        <Stat label="In delivery" value={String(orders.filter((order) => order.status === 'shipped').length)} detail={`${overview.delivered_orders} delivered`} icon={<Truck />} />
      </div>
      <div className="admin-summary-grid"><div className="admin-summary-card"><span className="eyebrow">CATALOG HEALTH</span><div className="admin-summary-numbers"><span><b>{overview.active_products}</b> active products</span><span><b>{overview.archived_products}</b> archived</span><span className={overview.low_stock_products ? 'text-alert' : ''}><b>{overview.low_stock_products}</b> low stock (3 or fewer)</span></div><button className="text-action" onClick={() => setSection('products')}>Manage products <ArrowRight size={14} /></button></div><div className="admin-summary-card"><span className="eyebrow">RECENT ORDERS</span>{orders.slice(0, 4).length ? orders.slice(0, 4).map((order) => <div className="admin-recent-order" key={order.id}><div><b>{order.order_code}</b><span>{order.customer_name} · {order.shipping_city}</span></div><div><strong>{formatPrice(order.total)}</strong><StatusPill value={order.status} /></div></div>) : <p className="admin-empty">No sales have been recorded yet.</p>}<button className="text-action" onClick={() => setSection('orders')}>Open sales & delivery <ArrowRight size={14} /></button></div></div>
    </>}

    {section === 'products' && <div className="admin-product-layout">
      <section className="admin-card admin-product-form-card"><div className="admin-card-heading"><div><span className="eyebrow">CATALOG</span><h2>{editingProductId ? 'Edit product' : 'Add a product'}</h2></div>{editingProductId && <button className="icon-button" onClick={cancelProductEdit} aria-label="Cancel edit"><X size={17} /></button>}</div>
        <form className="admin-form admin-product-form" onSubmit={saveProduct}>
          <div className="admin-form-row"><label>Product name<input value={productDraft.name} onChange={(e) => setProductDraft({ ...productDraft, name: e.target.value })} required maxLength={180} /></label><label>Brand<input value={productDraft.brand} onChange={(e) => setProductDraft({ ...productDraft, brand: e.target.value })} required maxLength={80} /></label></div>
          <label>Category<select value={productDraft.category_id} onChange={(e) => setProductDraft({ ...productDraft, category_id: e.target.value })} required><option value="">Choose category</option>{categories.map((category) => <option value={category.id} key={category.id}>{category.name}</option>)}</select></label>
          <label>Description<textarea rows={3} value={productDraft.description} onChange={(e) => setProductDraft({ ...productDraft, description: e.target.value })} required maxLength={5000} /></label>
          <div className="admin-form-row"><label>Price (MAD)<input type="number" min="0.01" step="0.01" value={productDraft.price} onChange={(e) => setProductDraft({ ...productDraft, price: e.target.value })} required /></label><label>Stock quantity<input type="number" min="0" step="1" value={productDraft.stock} onChange={(e) => setProductDraft({ ...productDraft, stock: e.target.value })} required /></label></div>
          <div className="admin-form-row"><label>SKU <span>optional</span><input value={productDraft.sku} onChange={(e) => setProductDraft({ ...productDraft, sku: e.target.value })} maxLength={64} /></label><label>Rating (0–5)<input type="number" min="0" max="5" step="0.1" value={productDraft.rating} onChange={(e) => setProductDraft({ ...productDraft, rating: e.target.value })} /></label></div>
          <label>Image URL <span>Use an HTTPS image address</span><input type="url" value={productDraft.image_url} onChange={(e) => setProductDraft({ ...productDraft, image_url: e.target.value })} placeholder="https://…" /></label>
          <label>Image description<input value={productDraft.image_alt} onChange={(e) => setProductDraft({ ...productDraft, image_alt: e.target.value })} maxLength={240} /></label>
          <label>Manufacturer/source URL <span>optional</span><input type="url" value={productDraft.source_url} onChange={(e) => setProductDraft({ ...productDraft, source_url: e.target.value })} placeholder="https://…" /></label>
          <label>Specifications <span>JSON object</span><textarea rows={5} className="admin-json-input" value={productDraft.specifications} onChange={(e) => setProductDraft({ ...productDraft, specifications: e.target.value })} /></label>
          <label className="admin-check"><input type="checkbox" checked={productDraft.is_active} onChange={(e) => setProductDraft({ ...productDraft, is_active: e.target.checked })} /> Show in public shop</label>
          <label className="admin-check"><input type="checkbox" checked={productDraft.is_store_item} onChange={(e) => setProductDraft({ ...productDraft, is_store_item: e.target.checked })} /> Allow customer orders for this product</label>
          <button className="button button-primary" type="submit" disabled={working}>{working ? <LoaderCircle className="spin" size={16} /> : editingProductId ? <Save size={16} /> : <Plus size={16} />}{editingProductId ? 'Save changes' : 'Add product'}</button>
        </form>
      </section>
      <section className="admin-card admin-product-list-card"><div className="admin-card-heading"><div><span className="eyebrow">INVENTORY</span><h2>Products <small>{products.length}</small></h2></div><input className="admin-search" placeholder="Search products or SKU" value={productSearch} onChange={(e) => setProductSearch(e.target.value)} /></div>
        <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Product</th><th>Price</th><th>Stock</th><th>Status</th><th>Actions</th></tr></thead><tbody>
          {visibleProducts.map((product) => <tr key={product.id}><td><div className="admin-product-cell"><span>{product.name}</span><small>{product.brand}{product.sku ? ` · ${product.sku}` : ''}</small></div></td><td>{formatPrice(product.price)}</td><td><span className={product.stock <= 3 ? 'text-alert' : ''}>{product.stock}</span></td><td><div className="admin-status-stack"><StatusPill value={product.is_active === false ? 'archived' : 'active'} />{product.is_store_item && <StatusPill value="for-sale" />}</div></td><td><div className="admin-row-actions"><button onClick={() => editProduct(product)}>Edit</button><button onClick={() => void toggleProductActive(product)} disabled={working}>{product.is_active === false ? 'Restore' : 'Archive'}</button></div></td></tr>)}
          {!visibleProducts.length && <tr><td colSpan={5} className="admin-empty">No products match that search.</td></tr>}
        </tbody></table></div>
      </section>
    </div>}

    {section === 'orders' && <div className="admin-orders-layout">
      <section className="admin-card admin-order-create"><div className="admin-card-heading"><div><span className="eyebrow">NEW SALE</span><h2>Record an order</h2></div><PackageCheck size={19} /></div><p>Log a phone, social, or in-person sale. Stock is reserved and deducted when saved.</p>
        <form className="admin-form" onSubmit={recordOrder}>
          <div className="admin-form-row"><label>Customer name<input value={newOrder.customer_name} onChange={(e) => setNewOrder({ ...newOrder, customer_name: e.target.value })} required /></label><label>Phone<input type="tel" value={newOrder.customer_phone} onChange={(e) => setNewOrder({ ...newOrder, customer_phone: e.target.value })} required /></label></div>
          <label>Email <span>optional</span><input type="email" value={newOrder.customer_email} onChange={(e) => setNewOrder({ ...newOrder, customer_email: e.target.value })} /></label>
          <label>Delivery address<textarea rows={2} value={newOrder.shipping_address} onChange={(e) => setNewOrder({ ...newOrder, shipping_address: e.target.value })} required /></label>
          <div className="admin-form-row"><label>City<input value={newOrder.shipping_city} onChange={(e) => setNewOrder({ ...newOrder, shipping_city: e.target.value })} required /></label><label>Delivery fee (MAD)<input type="number" min="0" step="0.01" value={newOrder.shipping_fee} onChange={(e) => setNewOrder({ ...newOrder, shipping_fee: e.target.value })} /></label></div>
          <div className="admin-form-row"><label>Product<select value={newOrder.product_id} onChange={(e) => setNewOrder({ ...newOrder, product_id: e.target.value })} required><option value="">Choose product</option>{products.filter((product) => product.is_active !== false && product.is_store_item).map((product) => <option value={product.id} key={product.id}>{product.name} · {product.stock} available · {formatPrice(product.price)}</option>)}</select></label><label>Quantity<input type="number" min="1" step="1" value={newOrder.quantity} onChange={(e) => setNewOrder({ ...newOrder, quantity: e.target.value })} required /></label></div>
          <div className="admin-form-row"><label>Delivery company<input value={newOrder.delivery_provider} onChange={(e) => setNewOrder({ ...newOrder, delivery_provider: e.target.value })} placeholder="Carrier name" /></label><label>Tracking number<input value={newOrder.tracking_number} onChange={(e) => setNewOrder({ ...newOrder, tracking_number: e.target.value })} /></label></div>
          <label>Order notes <span>optional</span><textarea rows={2} value={newOrder.notes} onChange={(e) => setNewOrder({ ...newOrder, notes: e.target.value })} /></label>
          <button className="button button-primary" type="submit" disabled={working || !products.some((product) => product.is_active !== false && product.is_store_item)}><Plus size={16} /> Record sale · cash on delivery</button>
        </form>
      </section>
      <section className="admin-card admin-order-list"><div className="admin-card-heading"><div><span className="eyebrow">FULFILLMENT</span><h2>Sales & delivery <small>{orders.length}</small></h2></div><button className="icon-button" onClick={() => void loadStore()} aria-label="Refresh orders"><ChevronDown size={17} /></button></div>
        {!orders.length ? <div className="admin-empty">No orders yet. Record a sale to start tracking revenue and delivery.</div> : <div className="admin-order-stack">{orders.map((order) => {
          const draft = orderDrafts[order.id] ?? { status: order.status, payment_status: order.payment_status, delivery_provider: order.delivery_provider ?? '', tracking_number: order.tracking_number ?? '', notes: order.notes ?? '', shipping_fee: String(order.shipping_fee) }
          return <article className="admin-order-card" key={order.id}>
            <div className="admin-order-title"><div><span className="eyebrow">{order.order_code} · {new Date(order.created_at).toLocaleDateString()}</span><h3>{order.customer_name}</h3><span>{order.customer_phone}{order.customer_email ? ` · ${order.customer_email}` : ''}</span></div><div className="admin-order-total"><b>{formatPrice(order.total)}</b><small>{order.payment_method === 'cash_on_delivery' ? 'Cash on delivery' : order.payment_method}</small></div></div>
            <div className="admin-order-items">{order.items.map((item) => <div key={item.id}><span>{item.quantity} × {item.product_name}</span><strong>{formatPrice(item.line_total)}</strong></div>)}<div><span>Delivery · {order.shipping_city}</span><strong>{formatPrice(order.shipping_fee)}</strong></div></div>
            <label className="admin-order-address">Delivery address<p>{order.shipping_address}</p></label>
            <div className="admin-order-controls"><label>Order status<select value={draft.status} onChange={(e) => setOrderDrafts({ ...orderDrafts, [order.id]: { ...draft, status: e.target.value as StoreOrder['status'] } })}>{statuses.map((value) => <option value={value} key={value}>{labelStatus(value)}</option>)}</select></label><label>Payment<select value={draft.payment_status} onChange={(e) => setOrderDrafts({ ...orderDrafts, [order.id]: { ...draft, payment_status: e.target.value as StoreOrder['payment_status'] } })}><option value="unpaid">Unpaid</option><option value="paid">Paid</option><option value="refunded">Refunded</option></select></label><label>Delivery fee (MAD)<input type="number" min="0" step="0.01" value={draft.shipping_fee} onChange={(e) => setOrderDrafts({ ...orderDrafts, [order.id]: { ...draft, shipping_fee: e.target.value } })} /></label><label>Delivery company<input value={draft.delivery_provider} onChange={(e) => setOrderDrafts({ ...orderDrafts, [order.id]: { ...draft, delivery_provider: e.target.value } })} placeholder="Carrier" /></label><label>Tracking number<input value={draft.tracking_number} onChange={(e) => setOrderDrafts({ ...orderDrafts, [order.id]: { ...draft, tracking_number: e.target.value } })} placeholder="Tracking ID" /></label></div>
            <div className="admin-order-save"><input aria-label="Internal order notes" value={draft.notes} onChange={(e) => setOrderDrafts({ ...orderDrafts, [order.id]: { ...draft, notes: e.target.value } })} placeholder="Internal notes" /><button className="button button-secondary" onClick={() => void saveOrder(order.id)} disabled={working}><Save size={15} /> Save order</button></div>
          </article>
        })}</div>}
      </section>
    </div>}
  </div>
}

function Stat({ label, value, detail, icon }: { label: string; value: string; detail: string; icon: React.ReactNode }) {
  return <div className="admin-stat-card"><span className="admin-stat-icon">{icon}</span><span>{label}</span><strong>{value}</strong><small>{detail}</small></div>
}

function StatusPill({ value }: { value: string }) {
  return <span className={`admin-status-pill status-${value}`}>{labelStatus(value)}</span>
}

function labelStatus(value: string) { return value.replaceAll('_', ' ').replace(/^\w/, (letter) => letter.toUpperCase()) }

function axiosMessage(reason: unknown, fallback: string) {
  if (typeof reason === 'object' && reason !== null && 'response' in reason) {
    const response = (reason as { response?: { data?: { detail?: unknown } } }).response
    if (typeof response?.data?.detail === 'string') return response.data.detail
  }
  return fallback
}
