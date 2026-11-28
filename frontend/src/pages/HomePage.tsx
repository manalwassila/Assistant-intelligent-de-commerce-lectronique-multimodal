import { ArrowDownRight, ArrowRight, ArrowUpRight, Bot, ChevronRight, Sparkles } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../lib/api'
import type { Category, Product } from '../types/api'
import ProductGrid from '../components/ProductGrid'

type Props = { compareIds: number[]; onToggleCompare: (product: Product) => void; onAddToCart: (product: Product) => void }

const categoryMeta: Record<string, { label: string; number: string }> = {
  Laptops: { label: 'Work, create, play.', number: '01' }, Smartphones: { label: 'Made for every day.', number: '02' },
  Headphones: { label: 'Find your focus.', number: '03' }, Smartwatches: { label: 'A little more in sync.', number: '04' },
  Tablets: { label: 'Big ideas, untethered.', number: '05' }, Accessories: { label: 'The finishing touches.', number: '06' },
}

export default function HomePage({ compareIds, onToggleCompare, onAddToCart }: Props) {
  const navigate = useNavigate()
  const [categories, setCategories] = useState<Category[]>([])
  const [featured, setFeatured] = useState<Product[]>([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    Promise.all([api.get<Category[]>('/categories'), api.get<Product[]>('/products', { params: { sort_by: 'rating', limit: 4 } })])
      .then(([categoryResponse, productResponse]) => {
        if (active) { setCategories(categoryResponse.data); setFeatured(productResponse.data) }
      })
      .catch(() => {})
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  function search(event: FormEvent) {
    event.preventDefault()
    navigate(`/shop?q=${encodeURIComponent(query.trim())}`)
  }

  return (
    <>
      <section className="hero-section">
        <div className="hero-copy">
          <span className="eyebrow"><span className="eyebrow-dot" /> A more thoughtful way to shop</span>
          <h1>Find your next<br /><em>favorite thing.</em></h1>
          <p>Good choices start with a better question. Tell us what you need, or explore a curated catalog built around the details that matter.</p>
          <form className="hero-search" onSubmit={search}>
            <Sparkles size={19} aria-hidden="true" />
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Try “laptop for coding under 8000 MAD”" aria-label="Search products" />
            <button type="submit" aria-label="Search"><ArrowRight size={19} /></button>
          </form>
          <div className="hero-quicklinks"><Link to="/shop">Explore the shop <ArrowUpRight size={15} /></Link><span>Thoughtful picks. Clear details.</span></div>
        </div>
        <div className="hero-art" aria-label="Featured technology collection">
          <div className="hero-art-glow" />
          <div className="hero-orbit orbit-one" /><div className="hero-orbit orbit-two" />
          <div className="hero-art-label"><span>SMARTSHOP / 01</span><span>CONSIDERED TECH</span></div>
          <div className="hero-object phone-object"><div className="phone-screen"><span className="phone-dot" /><span className="phone-camera" /></div></div>
          <div className="hero-object tablet-object"><div className="tablet-screen"><span>Make room<br />for more.</span><i>O.</i></div></div>
          <div className="hero-object watch-object"><div className="watch-band" /><div className="watch-face"><span>09</span><b>42</b><small>MON · 18</small></div></div>
          <div className="hero-art-caption"><Bot size={16} /><span>Curiosity looks good on you.</span></div>
        </div>
      </section>

      <section className="section-block category-section">
        <div className="section-heading"><div><span className="eyebrow">THE COLLECTION</span><h2>Explore by category</h2></div><Link className="text-action" to="/shop">View everything <ArrowRight size={16} /></Link></div>
        <div className="category-grid">
          {categories.map((category) => {
            const meta = categoryMeta[category.name] ?? { label: category.description, number: '07' }
            return <Link className="category-tile" key={category.id} to={`/shop?category=${encodeURIComponent(category.name)}`}>
              <div className="category-tile-top"><span>{meta.number}</span><ArrowUpRight size={17} /></div>
              <div><h3>{category.name}</h3><p>{meta.label}</p><small>{category.product_count} considered picks</small></div>
            </Link>
          })}
          {!categories.length && !loading && <p className="inline-error">The catalog is not reachable. Start the backend and load the demo catalog.</p>}
        </div>
      </section>

      <section className="section-block featured-section">
        <div className="section-heading"><div><span className="eyebrow">A GOOD PLACE TO START</span><h2>Favorites from the catalog</h2></div><Link className="text-action" to="/shop">See all products <ArrowRight size={16} /></Link></div>
        <ProductGrid products={featured} compareIds={compareIds} onToggleCompare={onToggleCompare} onAddToCart={onAddToCart} loading={loading} />
      </section>

      <section className="assistant-banner">
        <div className="assistant-banner-icon"><Sparkles size={24} /></div>
        <div><span className="eyebrow">A LITTLE HELP, RIGHT THIS WAY</span><h2>Shopping is easier when you can just ask.</h2><p>Share your budget, your must-haves, or the way you plan to use it. We’ll search the catalog and show you what fits.</p></div>
        <Link className="button button-light" to="/assistant">Meet your assistant <ChevronRight size={17} /></Link>
        <ArrowDownRight className="banner-mark" size={60} />
      </section>
    </>
  )
}
