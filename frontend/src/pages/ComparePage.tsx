import { ArrowRight, Check, GitCompareArrows, Minus, Plus, Sparkles, Star, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { formatPrice, humanize, specEntries } from '../lib/format'
import type { CompareResult, Product } from '../types/api'

type Props = { compareIds: number[]; onToggleCompare: (product: Product) => void }

export default function ComparePage({ compareIds, onToggleCompare }: Props) {
  const [result, setResult] = useState<CompareResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    if (compareIds.length < 2) { setResult(null); return }
    setLoading(true); setError('')
    api.post<CompareResult>('/ai/compare', { product_ids: compareIds }).then(({ data }) => { if (active) setResult(data) }).catch(() => { if (active) setError('We could not load that comparison. Check the catalog connection.') }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [compareIds.join(',')])

  const products = result?.products ?? []
  const specKeys = [...new Set(products.flatMap((item) => specEntries(item.product.specifications).map(([key]) => key)))]

  return (
    <div className="page-shell compare-page">
      <section className="page-intro compare-intro"><span className="eyebrow">THE SIDE-BY-SIDE</span><h1>Compare with <em>clarity.</em></h1><p>Put the important details next to each other, then choose what feels right.</p></section>
      {error && <div className="error-panel"><p>{error}</p></div>}
      {compareIds.length < 2 ? <div className="empty-compare"><div className="empty-compare-icon"><GitCompareArrows size={27} /></div><span className="eyebrow">YOUR COMPARISON</span><h2>Two good options make a good comparison.</h2><p>Add at least two products from the shop to see their prices, ratings, specs, and trade-offs together.</p><div className="compare-empty-actions"><Link to="/shop" className="button button-primary">Explore the shop <ArrowRight size={16} /></Link><span>{compareIds.length} of 3 products selected</span></div></div> : loading || !result ? <div className="empty-compare"><div className="loading-spinner" /><h2>Bringing the details together</h2><p>Gathering product details from the catalog.</p></div> : <>
        <div className="comparison-toolbar"><span><span className="compare-live-dot" /> {products.length} products side by side</span><Link to="/shop">Add another <Plus size={15} /></Link></div>
        <div className="comparison-scroll"><div className="comparison-grid" style={{ gridTemplateColumns: `160px repeat(${products.length}, minmax(190px, 1fr))` }}>
          <div className="comparison-label empty-label">PRODUCT</div>
          {products.map(({ product }) => <div className="comparison-product-cell" key={product.id}><div className="comparison-product-image"><img src={product.image_url} alt="" onError={(event) => { event.currentTarget.style.display = 'none' }} /></div><span className="eyebrow">{product.brand} · {product.category.name}</span><Link to={`/products/${product.id}`} className="comparison-product-name">{product.name}</Link><button className="remove-comparison" onClick={() => onToggleCompare(product)}><X size={14} /> Remove</button></div>)}
          <div className="comparison-label">PRICE</div>{products.map(({ product }) => <div className="comparison-cell price-cell" key={product.id}>{formatPrice(product.price)}<small>Moroccan dirhams</small></div>)}
          <div className="comparison-label">RATING</div>{products.map(({ product }) => <div className="comparison-cell" key={product.id}><span className="rating"><Star size={14} fill="currentColor" /> {product.rating.toFixed(1)}</span><small>Out of 5 · demo rating</small></div>)}
          <div className="comparison-label">AVAILABILITY</div>{products.map(({ product }) => <div className="comparison-cell" key={product.id}>{product.stock > 0 ? <span className="availability"><Check size={15} /> {product.stock} in catalog</span> : <span className="availability unavailable"><Minus size={15} /> Out of stock</span>}</div>)}
          {specKeys.map((key) => <div className="comparison-row-fragment" key={key} style={{ display: 'contents' }}><div className="comparison-label" key={`${key}-label`}>{humanize(key)}</div>{products.map(({ product }) => <div className="comparison-cell spec-cell" key={`${key}-${product.id}`}>{product.specifications[key] === undefined ? <span className="not-listed">Not listed</span> : Array.isArray(product.specifications[key]) ? (product.specifications[key] as string[]).join(', ') : String(product.specifications[key])}</div>)}</div>)}
          <div className="comparison-label">ADVANTAGES</div>{products.map((item) => <div className="comparison-cell pro-cell" key={item.product.id}>{item.advantages.map((advantage) => <p key={advantage}><Check size={14} />{advantage}</p>)}</div>)}
          <div className="comparison-label">TRADE-OFFS</div>{products.map((item) => <div className="comparison-cell con-cell" key={item.product.id}>{item.disadvantages.map((disadvantage) => <p key={disadvantage}><Minus size={14} />{disadvantage}</p>)}</div>)}
        </div></div>
        <section className="comparison-summary"><div className="summary-mark"><Sparkles size={19} /></div><div><span className="eyebrow">THE SHORT VERSION · {result.mode === 'fallback' ? 'CATALOG SUMMARY' : `${result.mode.toUpperCase()} ASSISTED`}</span><h2>A clearer picture.</h2><p>{result.summary}</p></div></section>
      </>}
    </div>
  )
}
