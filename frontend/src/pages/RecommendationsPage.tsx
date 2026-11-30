import { ArrowRight, Cpu, LoaderCircle, Search, Sparkles, WandSparkles } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import ProductGrid from '../components/ProductGrid'
import { api } from '../lib/api'
import type { ChatResult, Product } from '../types/api'

type Props = { compareIds: number[]; wishlistIds: number[]; onToggleCompare: (product: Product) => void; onToggleWishlist: (product: Product) => void; onAddToCart: (product: Product) => void }
const prompts = ['Laptop for programming under 8000 MAD', 'Phone with a great camera', 'Headphones for commuting', 'Best value smartwatch']

export default function RecommendationsPage({ compareIds, wishlistIds, onToggleCompare, onToggleWishlist, onAddToCart }: Props) {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState<ChatResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function find(event?: FormEvent, prompt = query) {
    event?.preventDefault()
    const trimmed = prompt.trim()
    if (!trimmed || loading) return
    setQuery(trimmed); setLoading(true); setError('')
    try {
      const response = await api.post<ChatResult>('/ai/recommend', { query: trimmed, limit: 6 })
      setResult(response.data)
    } catch {
      setError('Recommendations are unavailable right now. Check the catalog connection and try again.')
      setResult(null)
    } finally { setLoading(false) }
  }

  return <div className="page-shell recommendations-page">
    <section className="recommendation-hero"><div className="recommendation-hero-copy"><span className="eyebrow"><Sparkles size={13} /> PERSONALIZED TO YOUR REQUEST</span><h1>Picked for <em>you.</em></h1><p>Tell SmartShop what you need, your budget, or how you’ll use it. We’ll rank real catalog products and explain why they fit.</p><form className="recommendation-search" onSubmit={(event) => void find(event)}><Search size={18} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="e.g. A laptop for design under 10,000 MAD" aria-label="Describe what you need" /><button type="submit" disabled={loading || !query.trim()}>{loading ? <LoaderCircle className="spin" size={17} /> : <>Find my picks <ArrowRight size={16} /></>}</button></form><div className="recommendation-prompts">{prompts.map((prompt) => <button key={prompt} onClick={() => void find(undefined, prompt)}>{prompt}</button>)}</div></div><div className="recommendation-orbit" aria-hidden="true"><div className="rec-orbit-line" /><div className="rec-orbit-node node-one"><Cpu size={20} /></div><div className="rec-orbit-node node-two"><Sparkles size={20} /></div><div className="rec-orbit-node node-three"><WandSparkles size={20} /></div><div className="rec-orbit-center"><Sparkles size={34} /></div><span>SMART MATCH</span></div></section>
    {error && <div className="error-panel" role="alert"><h3>Could not find recommendations</h3><p>{error}</p></div>}
    {loading && <div className="recommendation-loading"><LoaderCircle className="spin" /><span>Matching your needs to the catalog…</span></div>}
    {result && !loading && <section className="recommendation-results"><div className="section-heading"><div><span className="eyebrow">BASED ON YOUR REQUEST</span><h2>{result.products.length ? 'Your closest matches' : 'Let’s adjust the search'}</h2></div><span className="recommendation-count">{result.products.length} catalog matches</span></div><p className="recommendation-summary">{result.answer}</p>{result.criteria.requirements.length > 0 && <div className="matched-needs">{result.criteria.requirements.map((item) => <span key={item}>{item}</span>)}{result.criteria.max_price && <span>Up to {Number(result.criteria.max_price).toLocaleString('fr-MA')} MAD</span>}</div>}<ProductGrid products={result.products.map((item) => item.product)} compareIds={compareIds} wishlistIds={wishlistIds} onToggleCompare={onToggleCompare} onToggleWishlist={onToggleWishlist} onAddToCart={onAddToCart} emptyTitle="No products matched that request" />{result.products.length > 0 && <div className="recommendation-reasons">{result.products.slice(0, 3).map((item, index) => <article key={item.product.id}><span>0{index + 1}</span><div><b>Why {item.product.name}?</b><p>{item.explanation}</p>{item.tradeoffs.length > 0 && <small>Consider: {item.tradeoffs.join(' · ')}</small>}</div></article>)}</div>}</section>}
    {!result && !loading && !error && <section className="recommendation-start"><div><span className="eyebrow">HOW IT WORKS</span><h2>Good recommendations start with context.</h2><p>Describe a device, budget, or must-have. SmartShop compares the request against catalog prices, stock, and specifications.</p></div><Link to="/assistant" className="button button-secondary"><Sparkles size={16} /> Ask the AI assistant</Link></section>}
  </div>
}
