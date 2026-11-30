import { ArrowDownWideNarrow, Search, SlidersHorizontal, X } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../lib/api'
import type { Category, Product } from '../types/api'
import ProductGrid from '../components/ProductGrid'

type Props = { compareIds: number[]; wishlistIds: number[]; onToggleCompare: (product: Product) => void; onToggleWishlist: (product: Product) => void; onAddToCart: (product: Product) => void }

export default function ShopPage({ compareIds, wishlistIds, onToggleCompare, onToggleWishlist, onAddToCart }: Props) {
  const [params, setParams] = useSearchParams()
  const [categories, setCategories] = useState<Category[]>([])
  const [products, setProducts] = useState<Product[]>([])
  const [q, setQ] = useState(params.get('q') ?? '')
  const [category, setCategory] = useState(params.get('category') ?? '')
  const [brand, setBrand] = useState('')
  const [minPrice, setMinPrice] = useState('')
  const [maxPrice, setMaxPrice] = useState('')
  const [sortBy, setSortBy] = useState('relevance')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [brands, setBrands] = useState<string[]>([])

  useEffect(() => {
    Promise.all([api.get<Category[]>('/categories'), api.get<Product[]>('/products', { params: { limit: 100 } })])
      .then(([categoryResponse, productResponse]) => {
        setCategories(categoryResponse.data)
        setBrands([...new Set(productResponse.data.map((product) => product.brand))].sort())
      })
      .catch(() => setCategories([]))
  }, [])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    api.get<Product[]>('/products', { params: { q: q || undefined, category: category || undefined, brand: brand || undefined, min_price: minPrice || undefined, max_price: maxPrice || undefined, sort_by: sortBy, limit: 60 } })
      .then((response) => { if (active) setProducts(response.data) })
      .catch(() => { if (active) { setProducts([]); setError('We could not reach the catalog. Check that the API is running and the demo data is loaded.') } })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [q, category, brand, minPrice, maxPrice, sortBy])

  function submitSearch(event: FormEvent) {
    event.preventDefault()
    setParams((current) => {
      const next = new URLSearchParams(current)
      if (q.trim()) next.set('q', q.trim())
      else next.delete('q')
      return next
    })
  }

  function clearFilters() {
    setQ(''); setCategory(''); setBrand(''); setMinPrice(''); setMaxPrice(''); setSortBy('relevance'); setParams({})
  }

  return (
    <div className="page-shell shop-page">
      <section className="page-intro"><span className="eyebrow">THE SMARTSHOP EDIT</span><h1>Find your <em>fit.</em></h1><p>Good tech, with the details up front. Browse the collection and narrow it down to what matters to you.</p></section>
      <div className="shop-toolbar">
        <form className="shop-search" onSubmit={submitSearch}><Search size={18} /><input value={q} onChange={(event) => setQ(event.target.value)} placeholder="Search products, brands, or features" aria-label="Search products" /><button type="submit">Search</button></form>
        <label className="sort-select"><ArrowDownWideNarrow size={17} /><span className="sr-only">Sort products</span><select value={sortBy} onChange={(event) => setSortBy(event.target.value)}><option value="relevance">Recommended</option><option value="price_asc">Price: low to high</option><option value="price_desc">Price: high to low</option><option value="rating">Top rated</option><option value="name">Name</option></select></label>
      </div>
      <div className="shop-layout">
        <aside className="filter-panel">
          <div className="filter-title"><span><SlidersHorizontal size={17} /> Filters</span><button onClick={clearFilters} className="clear-button">Reset</button></div>
          <label className="filter-label">Category<select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option>{categories.map((item) => <option key={item.id} value={item.name}>{item.name}</option>)}</select></label>
          <label className="filter-label">Brand<select value={brand} onChange={(event) => setBrand(event.target.value)}><option value="">All brands</option>{brands.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
          <label className="filter-label">Minimum price <span className="filter-hint">MAD</span><input type="number" min="0" step="100" placeholder="No minimum" value={minPrice} onChange={(event) => setMinPrice(event.target.value)} /></label>
          <label className="filter-label">Maximum price <span className="filter-hint">MAD</span><input type="number" min="0" step="100" placeholder="No maximum" value={maxPrice} onChange={(event) => setMaxPrice(event.target.value)} /></label>
          <div className="filter-note"><span className="filter-note-dot" /><p>Each listing shows its catalog price and availability. Store-enabled products can be ordered online.</p></div>
        </aside>
        <main className="shop-results">
          <div className="results-heading"><div><span className="eyebrow">THE COLLECTION</span><h2>{category || 'All products'}</h2></div><span>{loading ? 'Finding a good fit…' : `${products.length} ${products.length === 1 ? 'product' : 'products'}`}</span></div>
          {error ? <div className="error-panel"><h3>Catalog connection needed</h3><p>{error}</p></div> : <ProductGrid products={products} compareIds={compareIds} wishlistIds={wishlistIds} onToggleCompare={onToggleCompare} onToggleWishlist={onToggleWishlist} onAddToCart={onAddToCart} loading={loading} emptyTitle="Nothing matched those filters" />}
          {!loading && !error && products.length > 0 && <button className="button button-quiet clear-filters" onClick={clearFilters}><X size={15} /> Clear filters</button>}
        </main>
      </div>
    </div>
  )
}
