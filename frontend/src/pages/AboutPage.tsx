import { ArrowUpRight, Bot, Database, HeartHandshake, Layers3, ShieldCheck, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'

const principles = [
  { icon: Database, title: 'Catalog first', text: 'Every product, price, stock figure, and specification comes from the catalog. The assistant has no authority to make those details up.' },
  { icon: Sparkles, title: 'Helpful by design', text: 'Describe a need in everyday language. The recommendation engine turns budget, category, and technical requirements into useful matches.' },
  { icon: ShieldCheck, title: 'Useful without a key', text: 'Search, filters, product comparison, and local recommendations work without a paid AI service or API key.' },
]

export default function AboutPage() {
  return (
    <div className="page-shell about-page">
      <section className="about-hero"><div><span className="eyebrow">A SMALLER STEP TO A BETTER CHOICE</span><h1>Less scrolling.<br /><em>More knowing.</em></h1><p>SmartShop AI is an academic project exploring how conversational AI can make online shopping feel a little more considered and a lot more personal.</p><Link to="/assistant" className="button button-primary">Talk to the assistant <ArrowUpRight size={16} /></Link></div><div className="about-graphic"><div className="about-graphic-ring" /><div className="about-graphic-center"><Bot size={36} /><span>S.</span></div><span className="about-graphic-tag tag-one">UNDERSTAND</span><span className="about-graphic-tag tag-two">RETRIEVE</span><span className="about-graphic-tag tag-three">RECOMMEND</span><Sparkles className="about-sparkle" size={19} /></div></section>
      <section className="about-principles"><div className="section-heading"><div><span className="eyebrow">THE WAY WE THINK ABOUT IT</span><h2>Helpful. Honest. Human.</h2></div></div><div className="principles-grid">{principles.map(({ icon: Icon, title, text }, index) => <article className="principle-card" key={title}><div className="principle-top"><Icon size={20} /><span>0{index + 1}</span></div><h3>{title}</h3><p>{text}</p></article>)}</div></section>
      <section className="about-how"><div className="about-how-copy"><span className="eyebrow">BEHIND THE EXPERIENCE</span><h2>One assistant,<br />three thoughtful steps.</h2><p>The system reads a shopper's message, searches structured product data, then ranks the items that fit. If an LLM key is configured, it can help phrase an answer from those retrieved records. If not, the same catalog-backed recommendations still work.</p><Link className="text-action" to="/shop">See what's in the catalog <ArrowUpRight size={15} /></Link></div><div className="workflow-list"><div><span>01</span><div><h3>Understand the request</h3><p>Find the category, budget, brand preferences, and technical needs.</p></div><HeartHandshake size={20} /></div><div><span>02</span><div><h3>Retrieve catalog facts</h3><p>Search products and specifications stored in PostgreSQL.</p></div><Database size={20} /></div><div><span>03</span><div><h3>Recommend with reasons</h3><p>Rank available items and make the match easy to compare.</p></div><Layers3 size={20} /></div></div></section>
      <section className="stack-strip"><div><span className="eyebrow">BUILT WITH</span><h2>A practical stack for a practical idea.</h2></div><div className="stack-pills"><span>React + TypeScript</span><span>FastAPI</span><span>PostgreSQL</span><span>SQLAlchemy</span><span>Gemini · optional</span><span>OpenAI · optional</span></div></section>
    </div>
  )
}
