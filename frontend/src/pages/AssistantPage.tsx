import { ArrowUp, Bot, Camera, CircleHelp, ExternalLink, Globe2, Sparkles, Store, UserRound, X } from 'lucide-react'
import { useRef, useState, type ChangeEvent, type FormEvent, type KeyboardEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { formatPrice } from '../lib/format'
import type { ChatResult, Product } from '../types/api'

type Props = { compareIds: number[]; onToggleCompare: (product: Product) => void }
type Message = { id: number; role: 'assistant' | 'user'; content: string; result?: ChatResult; image?: string }
const suggestions = ['Laptop for programming under 8000 MAD', 'Smartphone with a great camera under 4000 MAD', 'Headphones with noise cancellation and long battery']
const MAX_LENS_UPLOAD_BYTES = 450 * 1024

function readAsDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => typeof reader.result === 'string' ? resolve(reader.result) : reject(new Error('Image could not be read'))
    reader.onerror = () => reject(new Error('Image could not be read'))
    reader.readAsDataURL(blob)
  })
}

async function preparePhoto(file: File): Promise<string> {
  if (file.size <= MAX_LENS_UPLOAD_BYTES) return readAsDataUrl(file)
  const bitmap = await createImageBitmap(file)
  try {
    let maxDimension = 1400
    let quality = 0.82
    for (let attempt = 0; attempt < 12; attempt += 1) {
      const scale = Math.min(1, maxDimension / Math.max(bitmap.width, bitmap.height))
      const canvas = document.createElement('canvas')
      canvas.width = Math.max(1, Math.round(bitmap.width * scale))
      canvas.height = Math.max(1, Math.round(bitmap.height * scale))
      const context = canvas.getContext('2d')
      if (!context) throw new Error('This browser cannot prepare the selected photo')
      context.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
      const compressed = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality))
      if (compressed && compressed.size <= MAX_LENS_UPLOAD_BYTES) return readAsDataUrl(compressed)
      if (quality > 0.48) quality -= 0.1
      else { maxDimension *= 0.8; quality = 0.76 }
    }
    throw new Error('This image could not be reduced enough for visual search. Choose a smaller photo.')
  } finally {
    bitmap.close()
  }
}

export default function AssistantPage({ compareIds, onToggleCompare }: Props) {
  const [messages, setMessages] = useState<Message[]>([{ id: 0, role: 'assistant', content: 'Hi, I’m your SmartShop guide. Tell me what you’re looking for, what you’ll use it for, or the budget you have in mind.' }])
  const [draft, setDraft] = useState('')
  const [loading, setLoading] = useState(false)
  const [pendingImage, setPendingImage] = useState<string | null>(null)
  const [imageError, setImageError] = useState('')
  const fileInputRef = useRef<HTMLInputElement>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  async function sendMessage(message = draft, imageDataUrl = pendingImage) {
    const trimmed = message.trim()
    if ((!trimmed && !imageDataUrl) || loading) return
    const text = trimmed || 'Identify this electronic product and find similar catalog items.'
    const history = messages.filter((item) => item.id !== 0).map((item) => ({ role: item.role, content: item.content })).slice(-12)
    setMessages((current) => [...current, { id: Date.now(), role: 'user', content: text, image: imageDataUrl ?? undefined }])
    setDraft('')
    setPendingImage(null)
    setImageError('')
    setLoading(true)
    try {
      const { data } = await api.post<ChatResult>('/ai/chat', { message: text, history, image_data_url: imageDataUrl })
      setMessages((current) => [...current, { id: Date.now() + 1, role: 'assistant', content: data.answer, result: data }])
    } catch {
      setMessages((current) => [...current, { id: Date.now() + 1, role: 'assistant', content: 'I couldn’t reach the catalog right now. Please check that the backend is running and the demo products have been loaded.' }])
    } finally {
      setLoading(false)
      requestAnimationFrame(() => scrollRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }))
    }
  }

  async function selectImage(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setImageError('Choose a JPEG, PNG, or WebP image.')
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setImageError('Images must be 5 MB or smaller.')
      return
    }
    try {
      setPendingImage(await preparePhoto(file))
      setImageError('')
    } catch (error) {
      setImageError(error instanceof Error ? error.message : 'I couldn’t prepare that photo. Please choose another file.')
    }
  }

  function submit(event: FormEvent) { event.preventDefault(); void sendMessage() }
  function onComposerKey(event: KeyboardEvent<HTMLTextAreaElement>) { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); void sendMessage() } }

  return (
    <div className="assistant-page page-shell">
      <div className="assistant-page-heading"><div><span className="eyebrow">YOUR PERSONAL SHOPPING GUIDE</span><h1>Let's find <em>your thing.</em></h1><p>Tell us what matters. We’ll look through the catalog and show the details behind every suggestion.</p></div><div className="assistant-status"><span /> Catalog connected</div></div>
      <div className="assistant-workspace">
        <aside className="assistant-side-note"><div className="assistant-side-icon"><Sparkles size={20} /></div><span className="eyebrow">A NOTE ON OUR PICKS</span><h3>Clear answers,<br />from real catalog data.</h3><p>We use the products, prices, stock, and specifications in this demo catalog. Product cards always show the source details.</p><div className="side-note-line" /><span className="side-note-index">SMARTSHOP AI · 01</span></aside>
        <section className="chat-panel" aria-label="SmartShop AI conversation">
          <div className="chat-topline"><span><Bot size={18} /> SmartShop Assistant</span><span className="chat-topline-tag"><span /> Ready to help</span></div>
          <div className="chat-messages" aria-live="polite">
            {messages.map((message) => <div className={`chat-message ${message.role}`} key={message.id}>
              <div className="message-avatar">{message.role === 'assistant' ? <Bot size={17} /> : <UserRound size={17} />}</div>
              <div className="message-content">{message.image && <img className="chat-user-image" src={message.image} alt="Product photo submitted for matching" />}<p>{message.content}</p>
                {message.result && <>
                  <div className="assistant-mode"><span>{message.result.mode === 'fallback' ? 'Catalog recommendation' : `${message.result.mode} assisted`}</span>{message.result.criteria.max_price && <span>Under {formatPrice(message.result.criteria.max_price)}</span>}</div>
                  {message.result.products.length > 0 && <div className="chat-product-list">{message.result.products.slice(0, 4).map((recommendation) => {
                    const product = recommendation.product
                    const selected = compareIds.includes(product.id)
                    return <article className="chat-product" key={product.id}>
                      <Link to={`/products/${product.id}`} className="chat-product-thumb"><img src={product.image_url} alt="" onError={(event) => { event.currentTarget.style.display = 'none' }} /></Link>
                      <div className="chat-product-info"><span>{product.brand} · {product.category.name}</span><Link to={`/products/${product.id}`}>{product.name}</Link><strong>{formatPrice(product.price)}</strong><small>{recommendation.explanation} · {recommendation.relevance_score}% match</small></div>
                      <button className={`mini-compare ${selected ? 'selected' : ''}`} title={selected ? 'Remove from comparison' : 'Add to comparison'} onClick={() => onToggleCompare(product)}>{selected ? '✓' : '+'}</button>
                    </article>
                  })}</div>}
                  {message.result.online_search_status !== 'skipped' && <section className="online-price-results" aria-label="Live online seller prices">
                    <div className="online-price-heading"><span><Globe2 size={15} /> Live seller prices</span><small>Morocco · direct seller pages</small></div>
                    {message.result.online_search_status === 'available' && <>
                      <div className="online-price-note">Prices shown by sellers · checked {message.result.online_searched_at ? new Date(message.result.online_searched_at).toLocaleTimeString() : 'just now'} · prices may change.</div>
                      <div className="online-offer-list">{message.result.online_results.map((offer, index) => <article className="online-offer" key={`${offer.source}-${offer.title}-${index}`}>
                        <div className="online-offer-thumb">{offer.thumbnail ? <img src={offer.thumbnail} alt="" onError={(event) => { event.currentTarget.style.display = 'none' }} /> : <Store size={16} />}</div>
                        <div className="online-offer-info"><a href={offer.link} target="_blank" rel="noopener noreferrer nofollow">{offer.title}<ExternalLink size={12} /></a><span>{offer.source}{offer.delivery ? ` · ${offer.delivery}` : ''}</span></div>
                        <strong>{offer.price}</strong>{offer.best_price && <em>Lowest listed</em>}
                      </article>)}</div>
                    </>}
                    {message.result.online_search_status === 'not_configured' && <p>To compare live seller prices, set <code>SERPAPI_API_KEY</code> in the backend <code>.env</code> file and restart FastAPI.</p>}
                    {message.result.online_search_status === 'unavailable' && <p>Online price search is temporarily unavailable. The local catalog results are still available.</p>}
                    {message.result.online_search_status === 'no_results' && <p>No online seller listings were found for this search.</p>}
                  </section>}
                </>}
              </div>
            </div>)}
            {loading && <div className="chat-message assistant"><div className="message-avatar"><Bot size={17} /></div><div className="typing-indicator" aria-label="Searching the catalog"><span /><span /><span /><small>Looking through the catalog</small></div></div>}
            <div ref={scrollRef} />
          </div>
          {messages.length === 1 && <div className="suggested-prompts"><span>Not sure where to begin?</span>{suggestions.map((prompt) => <button key={prompt} onClick={() => void sendMessage(prompt)}><CircleHelp size={15} />{prompt}</button>)}</div>}
          <form className="chat-composer" onSubmit={submit}>
            {pendingImage && <div className="chat-image-preview"><img src={pendingImage} alt="Selected product" /><span>Photo ready for matching</span><button type="button" onClick={() => setPendingImage(null)} aria-label="Remove selected photo"><X size={15} /></button></div>}
            {imageError && <p className="chat-image-error" role="alert">{imageError}</p>}
            <textarea value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={onComposerKey} placeholder="Describe what you’re looking for or add a product photo…" rows={2} maxLength={2000} aria-label="Message the shopping assistant" />
            <div className="composer-footer">
              <div className="composer-tools"><button type="button" className="chat-camera-button" onClick={() => fileInputRef.current?.click()} disabled={loading} aria-label="Add a product photo"><Camera size={15} /><span>Photo</span></button><span>Electronics only · photos sent to SerpApi for visual matching</span></div>
              <input ref={fileInputRef} className="sr-only" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={selectImage} aria-label="Choose product photo" />
              <button type="submit" disabled={(!draft.trim() && !pendingImage) || loading} aria-label="Send message"><ArrowUp size={18} /></button>
            </div>
          </form>
        </section>
      </div>
    </div>
  )
}
