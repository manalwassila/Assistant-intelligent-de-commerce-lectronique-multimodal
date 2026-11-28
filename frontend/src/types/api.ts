export type Category = {
  id: number
  name: string
  description: string
  product_count: number
}

export type Product = {
  id: number
  name: string
  description: string
  category: Category
  brand: string
  price: string | number
  image_url: string
  image_alt?: string | null
  source_url?: string | null
  rating: number
  stock: number
  sku?: string | null
  is_active?: boolean
  is_store_item?: boolean
  specifications: Record<string, unknown>
}

export type CartLine = { product_id: number; quantity: number }
export type OrderConfirmation = { order_code: string; total: string | number; status: string }

export type StoreOrder = {
  id: number
  order_code: string
  customer_name: string
  customer_phone: string
  customer_email: string | null
  shipping_address: string
  shipping_city: string
  subtotal: string | number
  shipping_fee: string | number
  total: string | number
  status: 'new' | 'confirmed' | 'processing' | 'shipped' | 'delivered' | 'cancelled'
  payment_status: 'unpaid' | 'paid' | 'refunded'
  payment_method: string
  delivery_provider: string | null
  tracking_number: string | null
  notes: string | null
  created_at: string
  updated_at: string
  items: Array<{ id: number; product_id: number | null; product_name: string; sku: string | null; unit_price: string | number; quantity: number; line_total: string | number }>
}

export type StoreOverview = {
  active_products: number
  archived_products: number
  low_stock_products: number
  total_orders: number
  open_orders: number
  delivered_orders: number
  gross_sales: string | number
  paid_sales: string | number
}

export type Recommendation = {
  product: Product
  relevance_score: number
  explanation: string
  matched_requirements: string[]
  tradeoffs: string[]
}

export type OnlinePrice = {
  title: string
  source: string
  price: string
  currency: string
  extracted_price: number | null
  link: string
  thumbnail: string | null
  delivery: string | null
  rating: number | null
  best_price: boolean
}

export type ChatResult = {
  answer: string
  mode: string
  products: Recommendation[]
  online_search_status: 'available' | 'not_configured' | 'unavailable' | 'no_results' | 'skipped'
  online_searched_at: string | null
  online_results: OnlinePrice[]
  criteria: {
    category?: string | null
    max_price?: string | number | null
    brand?: string | null
    requirements: string[]
  }
}

export type Comparison = {
  product: Product
  advantages: string[]
  disadvantages: string[]
}

export type CompareResult = {
  products: Comparison[]
  summary: string
  mode: string
}
