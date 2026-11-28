import { ArrowLeft, CheckCircle2, LoaderCircle, Minus, PackageCheck, Plus, ShoppingBag, Trash2 } from 'lucide-react'
import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { formatPrice, initials } from '../lib/format'
import type { CartLine, OrderConfirmation, Product } from '../types/api'

type Props = { cart: CartLine[]; onSetQuantity: (productId: number, quantity: number) => void; onRemove: (productId: number) => void; onOrderPlaced: () => void }
type CustomerForm = { customer_name: string; customer_phone: string; customer_email: string; shipping_city: string; shipping_address: string }
const emptyForm: CustomerForm = { customer_name: '', customer_phone: '', customer_email: '', shipping_city: '', shipping_address: '' }

export default function CartPage({ cart, onSetQuantity, onRemove, onOrderPlaced }: Props) {
  const [products, setProducts] = useState<Product[]>([])
  const [deliveryFee, setDeliveryFee] = useState(0)
  const [form, setForm] = useState<CustomerForm>(emptyForm)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [confirmation, setConfirmation] = useState<OrderConfirmation | null>(null)

  useEffect(() => {
    let active = true
    Promise.all([api.get<Product[]>('/products', { params: { limit: 100 } }), api.get<{ delivery_fee_mad: string | number }>('/orders/shipping-fee')])
      .then(([catalog, fee]) => { if (active) { setProducts(catalog.data); setDeliveryFee(Number(fee.data.delivery_fee_mad)) } })
      .catch(() => { if (active) setError('The store could not load its latest product and delivery information.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  const productById = useMemo(() => new Map(products.map((product) => [product.id, product])), [products])
  const lines = cart.map((line) => ({ ...line, product: productById.get(line.product_id) })).filter((line) => line.product)
  const unavailable = cart.filter((line) => {
    const product = productById.get(line.product_id)
    return !product || !product.is_store_item || product.is_active === false || line.quantity > product.stock
  })
  const subtotal = lines.reduce((sum, line) => sum + Number(line.product?.price ?? 0) * line.quantity, 0)

  async function checkout(event: FormEvent) {
    event.preventDefault(); setSubmitting(true); setError('')
    if (unavailable.length) { setError('Remove unavailable items or reduce quantities to the current stock.'); setSubmitting(false); return }
    try {
      const response = await api.post<OrderConfirmation>('/orders', {
        ...form, customer_email: form.customer_email || null,
        items: cart.map(({ product_id, quantity }) => ({ product_id, quantity })),
      })
      setConfirmation(response.data); onOrderPlaced()
    } catch (reason) {
      const detail = typeof reason === 'object' && reason !== null && 'response' in reason
        ? (reason as { response?: { data?: { detail?: unknown } } }).response?.data?.detail : null
      setError(typeof detail === 'string' ? detail : 'Your order could not be placed. Review the details and try again.')
    } finally { setSubmitting(false) }
  }

  if (confirmation) return <div className="page-shell cart-page"><div className="order-confirmation"><span><CheckCircle2 size={28} /></span><span className="eyebrow">ORDER RECEIVED</span><h1>Thank you for your order.</h1><p>Your order <strong>{confirmation.order_code}</strong> is recorded. Pay <strong>{formatPrice(confirmation.total)}</strong> on delivery. The store will contact you to confirm delivery.</p><Link to="/shop" className="button button-primary">Continue shopping <ShoppingBag size={16} /></Link></div></div>

  return <div className="page-shell cart-page">
    <Link to="/shop" className="back-link"><ArrowLeft size={16} /> Continue shopping</Link>
    <div className="cart-heading"><div><span className="eyebrow">YOUR BASKET</span><h1>Ready when <em>you are.</em></h1></div><span>{cart.reduce((sum, item) => sum + item.quantity, 0)} items</span></div>
    {error && <div className="admin-alert" role="alert">{error}</div>}
    {loading ? <div className="admin-loading"><LoaderCircle className="spin" /> Loading basket…</div> : cart.length === 0 ? <div className="cart-empty"><span><ShoppingBag size={23} /></span><h2>Your basket is empty</h2><p>Add an item marked for sale to place a cash-on-delivery order.</p><Link className="button button-primary" to="/shop">Browse products</Link></div> : <div className="cart-layout">
      <section className="cart-lines" aria-label="Items in your basket">
        {cart.map((line) => {
          const product = productById.get(line.product_id)
          const canOrder = !!product && product.is_active !== false && product.is_store_item === true
          return <article className={`cart-line ${canOrder ? '' : 'unavailable'}`} key={line.product_id}>
            <Link className="cart-line-image" to={`/products/${line.product_id}`}>{product?.image_url && <img src={product.image_url} alt={product.image_alt || product.name} onError={(event) => { event.currentTarget.style.display = 'none' }} />}<span>{initials(product?.category.name ?? 'Item')}</span></Link>
            <div className="cart-line-info"><span className="eyebrow">{product ? `${product.brand} · ${product.category.name}` : 'Unavailable item'}</span><Link to={`/products/${line.product_id}`}>{product?.name ?? `Product ${line.product_id}`}</Link>{!canOrder && <small className="text-alert">This item is not enabled for store orders.</small>}<div className="cart-quantity"><button aria-label={`Remove one ${product?.name ?? 'item'}`} disabled={!product || line.quantity <= 1} onClick={() => onSetQuantity(line.product_id, line.quantity - 1)}><Minus size={13} /></button><span>{line.quantity}</span><button aria-label={`Add one ${product?.name ?? 'item'}`} disabled={!product || line.quantity >= product.stock || !canOrder} onClick={() => onSetQuantity(line.product_id, line.quantity + 1)}><Plus size={13} /></button></div></div>
            <div className="cart-line-total"><strong>{product ? formatPrice(Number(product.price) * line.quantity) : '—'}</strong><button onClick={() => onRemove(line.product_id)} aria-label={`Remove ${product?.name ?? 'item'} from basket`}><Trash2 size={15} /></button></div>
          </article>
        })}
        {unavailable.length > 0 && <p className="cart-unavailable-note">Some items are unavailable for sale. Remove them before checkout.</p>}
      </section>
      <section className="cart-checkout"><div className="cart-summary"><span className="eyebrow">ORDER SUMMARY</span><div><span>Items subtotal</span><strong>{formatPrice(subtotal)}</strong></div><div><span>Delivery fee</span><strong>{formatPrice(deliveryFee)}</strong></div><div className="cart-total"><span>Total</span><strong>{formatPrice(subtotal + deliveryFee)}</strong></div><p><PackageCheck size={15} /> Cash on delivery · no card details collected</p></div>
        <form className="admin-form cart-customer-form" onSubmit={checkout}><span className="eyebrow">DELIVERY DETAILS</span><label>Full name<input autoComplete="name" value={form.customer_name} onChange={(e) => setForm({ ...form, customer_name: e.target.value })} required minLength={2} /></label><div className="admin-form-row"><label>Phone number<input autoComplete="tel" type="tel" value={form.customer_phone} onChange={(e) => setForm({ ...form, customer_phone: e.target.value })} required minLength={5} /></label><label>City<input autoComplete="address-level2" value={form.shipping_city} onChange={(e) => setForm({ ...form, shipping_city: e.target.value })} required minLength={2} /></label></div><label>Email <span>optional</span><input autoComplete="email" type="email" value={form.customer_email} onChange={(e) => setForm({ ...form, customer_email: e.target.value })} /></label><label>Street address<textarea autoComplete="street-address" rows={3} value={form.shipping_address} onChange={(e) => setForm({ ...form, shipping_address: e.target.value })} required minLength={4} /></label><button className="button button-primary" type="submit" disabled={submitting || !!unavailable.length || !lines.length}>{submitting ? <LoaderCircle className="spin" size={16} /> : <PackageCheck size={16} />} Place cash-on-delivery order</button><small>Your contact and address are shared with this store to arrange delivery.</small></form>
      </section>
    </div>}
  </div>
}
