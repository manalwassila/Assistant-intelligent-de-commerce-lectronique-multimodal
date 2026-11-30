import { ArrowUpRight, Check, GitCompareArrows, Heart, ShoppingBag, Star } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { Product } from '../types/api'
import { formatPrice, initials } from '../lib/format'

type Props = { product: Product; selected: boolean; saved: boolean; onToggleCompare: (product: Product) => void; onToggleWishlist: (product: Product) => void; onAddToCart: (product: Product) => void }

export default function ProductCard({ product, selected, saved, onToggleCompare, onToggleWishlist, onAddToCart }: Props) {
  return (
    <article className="product-card">
      <Link className="product-card-image" to={`/products/${product.id}`} aria-label={`View ${product.name}`}>
        <img src={product.image_url} alt="" loading="lazy" onError={(event) => { event.currentTarget.style.display = 'none' }} />
        <span className="image-fallback">{initials(product.category.name)}</span>
        {product.stock < 1 && <span className="stock-badge out">Out of stock</span>}
        {product.is_store_item && product.stock > 0 && <span className="stock-badge store-ready">Ready to ship</span>}
      </Link>
      <button className={`wishlist-button ${saved ? 'saved' : ''}`} onClick={() => onToggleWishlist(product)} aria-label={saved ? `Remove ${product.name} from saved items` : `Save ${product.name}`} aria-pressed={saved}><Heart size={17} fill={saved ? 'currentColor' : 'none'} /></button>
      <div className="product-card-body">
        <div className="eyebrow-row"><span>{product.category.name}</span><span className="rating"><Star size={14} fill="currentColor" /> {product.rating.toFixed(1)}</span></div>
        <Link className="product-title" to={`/products/${product.id}`}>{product.name}</Link>
        <p className="product-description">{product.description}</p>
        <div className="product-card-foot"><strong>{formatPrice(product.price)}</strong><span>{product.stock > 0 ? 'In stock' : 'Unavailable'}</span></div>
        <div className="product-actions">
          <Link className="text-action" to={`/products/${product.id}`}>Details <ArrowUpRight size={15} /></Link>
          <button className="compare-button cart-card-button" onClick={() => onAddToCart(product)} disabled={product.stock < 1 || product.is_store_item !== true} title={product.is_store_item ? 'Add to basket' : 'This catalog example is not enabled for store orders'}><ShoppingBag size={14} />{product.is_store_item ? 'Add to basket' : 'Demo item'}</button>
          <button className={`compare-button ${selected ? 'is-selected' : ''}`} onClick={() => onToggleCompare(product)} aria-pressed={selected}>
            {selected ? <Check size={15} /> : <GitCompareArrows size={15} />}{selected ? 'Added' : 'Compare'}
          </button>
        </div>
      </div>
    </article>
  )
}
