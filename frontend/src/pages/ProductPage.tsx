import { ArrowLeft, Check, GitCompareArrows, Heart, PackageCheck, ShieldCheck, ShoppingBag, Star, Truck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../lib/api'
import { formatPrice, humanize, initials, specEntries } from '../lib/format'
import type { Product } from '../types/api'

type Props = { compareIds: number[]; wishlistIds: number[]; onToggleCompare: (product: Product) => void; onToggleWishlist: (product: Product) => void; onAddToCart: (product: Product) => void }

export default function ProductPage({ compareIds, wishlistIds, onToggleCompare, onToggleWishlist, onAddToCart }: Props) {
  const { id } = useParams()
  const [product, setProduct] = useState<Product | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    setLoading(true)
    api.get<Product>(`/products/${id}`).then((response) => { if (active) setProduct(response.data) }).catch(() => { if (active) setError('This product could not be found in the catalog.') }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id])

  if (loading) return <div className="page-shell"><div className="detail-skeleton" /></div>
  if (!product) return <div className="page-shell error-panel"><h2>Product unavailable</h2><p>{error}</p><Link className="button button-secondary" to="/shop">Back to the shop</Link></div>
  const selected = compareIds.includes(product.id)
  const saved = wishlistIds.includes(product.id)
  return (
    <div className="page-shell product-page">
      <Link to="/shop" className="back-link"><ArrowLeft size={16} /> Back to the collection</Link>
      <section className="product-detail">
        <div className="detail-image"><img src={product.image_url} alt={product.image_alt || product.name} onError={(event) => { event.currentTarget.style.display = 'none' }} /><span className="image-fallback">{initials(product.category.name)}</span><span className="detail-index">SMARTSHOP / PRODUCT {String(product.id).padStart(2, '0')}</span></div>
        <div className="detail-copy"><span className="eyebrow">{product.category.name} · {product.brand}</span><h1>{product.name}</h1><div className="detail-rating"><span className="rating"><Star size={15} fill="currentColor" /> {product.rating.toFixed(1)}</span><span>Catalog rating</span><span className="rating-divider" /><span>{product.stock > 0 ? 'Available now' : 'Currently unavailable'}</span></div><p className="detail-description">{product.description}</p>
          <div className="detail-price">{formatPrice(product.price)}<small>{product.is_store_item ? 'Price in Moroccan dirhams · cash on delivery' : 'Catalog example price in Moroccan dirhams'}</small></div>
          {product.source_url && <p className="detail-source">Manufacturer product details: <a href={product.source_url} target="_blank" rel="noreferrer">official source</a></p>}
          <button className={`button ${selected ? 'button-secondary' : 'button-primary'} detail-compare`} onClick={() => onToggleCompare(product)}><GitCompareArrows size={17} /> {selected ? 'Remove from comparison' : 'Add to comparison'} {selected && <Check size={16} />}</button>
          <button className={`button button-secondary detail-save ${saved ? 'saved' : ''}`} onClick={() => onToggleWishlist(product)}><Heart size={17} fill={saved ? 'currentColor' : 'none'} />{saved ? 'Saved on this device' : 'Save for later'}</button>
          <button className="button button-primary detail-cart" disabled={product.stock < 1 || product.is_store_item !== true} onClick={() => onAddToCart(product)}><ShoppingBag size={17} />{product.is_store_item ? product.stock > 0 ? 'Add to basket' : 'Out of stock' : 'Demo item · not for sale'}</button>
          <div className="detail-promises"><span><PackageCheck size={17} /> {product.is_store_item ? 'Stock reserved at checkout' : 'Catalog listing'}</span><span><Truck size={17} /> {product.is_store_item ? 'Delivery tracked by the store' : 'Not enabled for orders'}</span><span><ShieldCheck size={17} /> Cash on delivery</span></div>
          <div className="specification-block"><div className="spec-heading"><div><span className="eyebrow">THE DETAILS</span><h2>Specifications</h2></div></div><dl className="spec-grid">{specEntries(product.specifications).map(([key, value]) => <div key={key}><dt>{humanize(key)}</dt><dd>{Array.isArray(value) ? value.join(', ') : String(value)}</dd></div>)}</dl></div>
          {Array.isArray(product.specifications.advantages) && <div className="pros-cons"><div><h3>Highlights</h3>{(product.specifications.advantages as string[]).map((item) => <p key={item}><Check size={15} />{item}</p>)}</div><div><h3>Trade-offs</h3>{(product.specifications.disadvantages as string[] | undefined)?.map((item) => <p key={item}><span className="tradeoff-dot" />{item}</p>)}</div></div>}
        </div>
      </section>
    </div>
  )
}
