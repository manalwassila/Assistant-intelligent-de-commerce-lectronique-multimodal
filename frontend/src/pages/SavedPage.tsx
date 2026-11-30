import { Heart, LoaderCircle, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import ProductGrid from '../components/ProductGrid'
import { api } from '../lib/api'
import type { Product } from '../types/api'

type Props = { wishlistIds: number[]; compareIds: number[]; onToggleCompare: (product: Product) => void; onToggleWishlist: (product: Product) => void; onAddToCart: (product: Product) => void }

export default function SavedPage({ wishlistIds, compareIds, onToggleCompare, onToggleWishlist, onAddToCart }: Props) {
  const [products, setProducts] = useState<Product[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    api.get<Product[]>('/products', { params: { limit: 100 } }).then(({ data }) => { if (active) setProducts(data) }).catch(() => { if (active) setError('Saved products could not be loaded. Check the catalog connection.') }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])
  const savedProducts = products.filter((product) => wishlistIds.includes(product.id))
  return <div className="page-shell saved-page"><section className="page-intro"><span className="eyebrow"><Heart size={13} /> YOUR SHORTLIST</span><h1>Keep the ones<br /><em>that feel right.</em></h1><p>Your saved products stay in this browser, ready for another look.</p></section>{error && <div className="error-panel" role="alert"><p>{error}</p></div>}{loading ? <div className="recommendation-loading"><LoaderCircle className="spin" /> Loading saved products…</div> : savedProducts.length ? <ProductGrid products={savedProducts} compareIds={compareIds} wishlistIds={wishlistIds} onToggleCompare={onToggleCompare} onToggleWishlist={onToggleWishlist} onAddToCart={onAddToCart} /> : <div className="saved-empty"><span><Heart size={23} /></span><h2>Your shortlist starts here.</h2><p>Tap the heart on any product to save it for later. Saved items are stored only in this browser.</p><Link className="button button-primary" to="/shop"><Sparkles size={16} /> Explore products</Link></div>}</div>
}
