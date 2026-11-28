export function formatPrice(price: string | number) {
  return new Intl.NumberFormat('fr-MA', {
    style: 'currency',
    currency: 'MAD',
    maximumFractionDigits: 0,
  }).format(Number(price))
}

export function initials(value: string) {
  return value.split(' ').map((part) => part[0]).slice(0, 2).join('').toUpperCase()
}

export function specEntries(specs: Record<string, unknown>) {
  return Object.entries(specs).filter(([key]) => !['advantages', 'disadvantages'].includes(key))
}

export function humanize(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}
