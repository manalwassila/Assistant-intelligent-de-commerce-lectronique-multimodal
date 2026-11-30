import { ArrowRight, Bot, GitCompareArrows, Heart, Home, Menu, ShoppingBag, Sparkles, Store, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, NavLink, Route, Routes } from 'react-router-dom'
import AboutPage from './pages/AboutPage'
import AssistantPage from './pages/AssistantPage'
import ComparePage from './pages/ComparePage'
import HomePage from './pages/HomePage'
import ProductPage from './pages/ProductPage'
import ShopPage from './pages/ShopPage'
import AdminPage from './pages/AdminPage'
import CartPage from './pages/CartPage'
import RecommendationsPage from './pages/RecommendationsPage'
import SavedPage from './pages/SavedPage'
import type { Product } from './types/api'
import type { CartLine } from './types/api'

function readSavedCompareList(): number[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem('omnishop-compare') ?? '[]')
    return Array.isArray(parsed) ? parsed.filter((item): item is number => Number.isInteger(item)).slice(0, 3) : []
  } catch { return [] }
}

function readSavedCart(): CartLine[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem('omnishop-cart') ?? '[]')
    return Array.isArray(parsed) ? parsed.filter((item): item is CartLine => item && Number.isInteger(item.product_id) && Number.isInteger(item.quantity) && item.quantity > 0) : []
  } catch { return [] }
}

function readWishlist(): number[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem('smartshop-wishlist') ?? '[]')
    return Array.isArray(parsed) ? parsed.filter((item): item is number => Number.isInteger(item)) : []
  } catch { return [] }
}

function NotFound() {
  return <div className="page-shell not-found"><span className="eyebrow">404 / WRONG TURN</span><h1>That page went<br /><em>somewhere else.</em></h1><p>The good news: the product catalog is still right here.</p><Link className="button button-primary" to="/shop">Back to the shop <ArrowRight size={16} /></Link></div>
}

export default function App() {
  const [compareIds, setCompareIds] = useState(readSavedCompareList)
  const [cart, setCart] = useState(readSavedCart)
  const [wishlistIds, setWishlistIds] = useState(readWishlist)
  const [toast, setToast] = useState('')
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(() => { localStorage.setItem('omnishop-compare', JSON.stringify(compareIds)) }, [compareIds])
  useEffect(() => { localStorage.setItem('omnishop-cart', JSON.stringify(cart)) }, [cart])
  useEffect(() => { localStorage.setItem('smartshop-wishlist', JSON.stringify(wishlistIds)) }, [wishlistIds])
  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(''), 2600)
    return () => window.clearTimeout(timer)
  }, [toast])

  function toggleCompare(product: Product) {
    if (compareIds.includes(product.id)) {
      setCompareIds((current) => current.filter((id) => id !== product.id))
      setToast(`${product.name} removed from comparison`)
    } else if (compareIds.length >= 3) {
      setToast('Compare up to three products at a time')
    } else {
      setCompareIds((current) => [...current, product.id])
      setToast(`${product.name} added to comparison`)
    }
  }

  function toggleWishlist(product: Product) {
    const saved = wishlistIds.includes(product.id)
    setWishlistIds((current) => saved ? current.filter((id) => id !== product.id) : [...current, product.id])
    setToast(saved ? `${product.name} removed from saved items` : `${product.name} saved on this device`)
  }

  function addToCart(product: Product) {
    if (!product.is_store_item || product.stock < 1) { setToast('This catalog item is not available for store orders'); return }
    const existing = cart.find((line) => line.product_id === product.id)
    if (existing && existing.quantity >= product.stock) { setToast('The basket already has all available stock'); return }
    setCart(existing ? cart.map((line) => line.product_id === product.id ? { ...line, quantity: line.quantity + 1 } : line) : [...cart, { product_id: product.id, quantity: 1 }])
    setToast(`${product.name} added to your basket`)
  }

  function setCartQuantity(productId: number, quantity: number) {
    setCart((current) => quantity < 1 ? current.filter((line) => line.product_id !== productId) : current.map((line) => line.product_id === productId ? { ...line, quantity } : line))
  }

  function removeFromCart(productId: number) { setCart((current) => current.filter((line) => line.product_id !== productId)) }
  function clearCart() { setCart([]) }

  return (
    <div className="app-frame">
      <header className="site-header">
        <Link className="brand-mark" to="/"><span className="brand-icon"><ShoppingBag size={17} /></span><span>Smart<span className="brand-light">Shop</span><i>AI</i></span></Link>
        <nav className={`site-nav ${mobileOpen ? 'mobile-open' : ''}`} aria-label="Main navigation">
          <NavLink to="/" onClick={() => setMobileOpen(false)}><Home size={15} /> Home</NavLink>
          <NavLink to="/shop" onClick={() => setMobileOpen(false)}>Shop</NavLink>
          <NavLink to="/assistant" onClick={() => setMobileOpen(false)} className={({ isActive }) => `nav-assistant ${isActive ? 'active' : ''}`}><Sparkles size={15} /> AI assistant</NavLink>
          <NavLink to="/recommendations" onClick={() => setMobileOpen(false)}>Recommendations</NavLink>
          <NavLink to="/about" onClick={() => setMobileOpen(false)}>About</NavLink>
        </nav>
        <div className="header-right"><Link className="header-saved" to="/saved" aria-label={`Saved items, ${wishlistIds.length}`}><Heart size={18} />{wishlistIds.length > 0 && <span>{wishlistIds.length}</span>}</Link><Link className="header-basket" to="/cart" aria-label={`Basket, ${cart.reduce((sum, line) => sum + line.quantity, 0)} items`}><ShoppingBag size={18} />{cart.reduce((sum, line) => sum + line.quantity, 0) > 0 && <span>{cart.reduce((sum, line) => sum + line.quantity, 0)}</span>}</Link><Link className="header-cta" to="/assistant">Ask SmartShop <ArrowRight size={15} /></Link></div>
        <button className="mobile-menu-button" onClick={() => setMobileOpen((open) => !open)} aria-label={mobileOpen ? 'Close navigation' : 'Open navigation'}>{mobileOpen ? <X /> : <Menu />}</button>
      </header>
      <main className="main-content">
        <Routes>
          <Route path="/" element={<HomePage compareIds={compareIds} wishlistIds={wishlistIds} onToggleCompare={toggleCompare} onToggleWishlist={toggleWishlist} onAddToCart={addToCart} />} />
          <Route path="/shop" element={<ShopPage compareIds={compareIds} wishlistIds={wishlistIds} onToggleCompare={toggleCompare} onToggleWishlist={toggleWishlist} onAddToCart={addToCart} />} />
          <Route path="/products/:id" element={<ProductPage compareIds={compareIds} wishlistIds={wishlistIds} onToggleCompare={toggleCompare} onToggleWishlist={toggleWishlist} onAddToCart={addToCart} />} />
          <Route path="/recommendations" element={<RecommendationsPage compareIds={compareIds} wishlistIds={wishlistIds} onToggleCompare={toggleCompare} onToggleWishlist={toggleWishlist} onAddToCart={addToCart} />} />
          <Route path="/saved" element={<SavedPage wishlistIds={wishlistIds} compareIds={compareIds} onToggleCompare={toggleCompare} onToggleWishlist={toggleWishlist} onAddToCart={addToCart} />} />
          <Route path="/assistant" element={<AssistantPage compareIds={compareIds} onToggleCompare={toggleCompare} />} />
          <Route path="/compare" element={<ComparePage compareIds={compareIds} onToggleCompare={toggleCompare} />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="/cart" element={<CartPage cart={cart} onSetQuantity={setCartQuantity} onRemove={removeFromCart} onOrderPlaced={clearCart} />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <footer className="site-footer"><Link className="brand-mark footer-brand" to="/"><span className="brand-icon"><ShoppingBag size={15} /></span><span>Smart<span className="brand-light">Shop</span><i>AI</i></span></Link><span>Considered tech. Clearer choices.</span><span>Saved items stay in this browser · Cash on delivery</span><Link to="/admin"><Store size={14} /> Store manager</Link><Link to="/about">About <ArrowRight size={14} /></Link></footer>
      {toast && <div className="toast-message" role="status"><span className="toast-dot" />{toast}</div>}
      <Link className={`floating-compare ${compareIds.length ? 'visible' : ''}`} to="/compare" aria-label={`Compare ${compareIds.length} products`}><GitCompareArrows size={17} /><span>Compare picks</span><b>{compareIds.length}</b></Link>
      <Link className="floating-assistant" to="/assistant" aria-label="Open shopping assistant"><Bot size={19} /></Link>
    </div>
  )
}
