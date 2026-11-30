import { Link } from 'react-router-dom'
import type { Product } from '../types/api'
import ProductCard from './ProductCard'

type Props = { products: Product[]; compareIds: number[]; wishlistIds: number[]; onToggleCompare: (product: Product) => void; onToggleWishlist: (product: Product) => void; onAddToCart: (product: Product) => void; loading?: boolean; emptyTitle?: string }

export default function ProductGrid({ products, compareIds, wishlistIds, onToggleCompare, onToggleWishlist, onAddToCart, loading, emptyTitle = 'No products found' }: Props) {
  if (loading) return <div className="product-grid" aria-label="Loading products">{Array.from({ length: 6 }, (_, index) => <div className="skeleton-card" key={index} />)}</div>
  if (!products.length) return <div className="empty-state"><span className="empty-orb">◎</span><h3>{emptyTitle}</h3><p>Try another category or adjust your filters.</p><Link className="button button-secondary" to="/shop">Browse the shop</Link></div>
  return <div className="product-grid">{products.map((product) => <ProductCard key={product.id} product={product} selected={compareIds.includes(product.id)} saved={wishlistIds.includes(product.id)} onToggleCompare={onToggleCompare} onToggleWishlist={onToggleWishlist} onAddToCart={onAddToCart} />)}</div>
}
