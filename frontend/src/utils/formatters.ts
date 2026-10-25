const currencyFormatter = new Intl.NumberFormat('ru-RU', {
  style: 'decimal',
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
})

const currencyDecimalFormatter = new Intl.NumberFormat('ru-RU', {
  style: 'decimal',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const compactCurrencyFormatter = new Intl.NumberFormat('ru-RU', {
  notation: 'compact',
  compactDisplay: 'short',
  maximumFractionDigits: 1,
})

const shortDateFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'short',
})

const fullDateFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
})

const timeFormatter = new Intl.DateTimeFormat('ru-RU', {
  hour: '2-digit',
  minute: '2-digit',
})

function toSafeNum(val: unknown): number {
  const num = Number(val ?? 0)
  return Number.isFinite(num) ? num : 0
}

function parseIsoParts(isoDate: string): [number, number, number] | null {
  if (!isoDate || typeof isoDate !== 'string') return null
  const clean = isoDate.includes('T') ? isoDate.split('T')[0] : isoDate
  const parts = clean.split('-')
  if (parts.length !== 3) return null
  const y = parseInt(parts[0], 10)
  const m = parseInt(parts[1], 10)
  const d = parseInt(parts[2], 10)
  if (Number.isNaN(y) || Number.isNaN(m) || Number.isNaN(d)) return null
  return [y, m, d]
}

export function safeRandomUUID(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    const v = c === 'x' ? r : (r & 0x3) | 0x8
    return v.toString(16)
  })
}

export function formatMoney(val: number | null | undefined): string {
  const num = toSafeNum(val)
  return `${currencyFormatter.format(Math.round(num))} ₽`
}

export function formatSignedMoney(val: number | null | undefined): string {
  const num = toSafeNum(val)
  const sign = num > 0 ? '+' : num < 0 ? '−' : ''
  return `${sign}${currencyFormatter.format(Math.round(Math.abs(num)))} ₽`
}

export function formatMoneyExact(val: number | null | undefined): string {
  const num = toSafeNum(val)
  return `${currencyDecimalFormatter.format(num)} ₽`
}

export function formatCompactMoney(val: number | null | undefined): string {
  const num = toSafeNum(val)
  return `${compactCurrencyFormatter.format(num)} ₽`
}

export function formatEventDate(raw: string | null | undefined): string {
  if (!raw) return ''
  const parsed = parseIsoParts(raw)
  if (!parsed) return raw
  const [year, month, day] = parsed
  const dateObj = new Date(year, month - 1, day)
  return shortDateFormatter.format(dateObj)
}

export function formatFullEventDate(raw: string | null | undefined): string {
  if (!raw) return '—'
  const parsed = parseIsoParts(raw)
  if (!parsed) return raw
  const [year, month, day] = parsed
  const dateObj = new Date(year, month - 1, day)
  return fullDateFormatter.format(dateObj)
}

export function formatChartDayMonth(raw: string): string {
  const parsed = parseIsoParts(raw)
  if (!parsed) return raw
  const [, month, day] = parsed
  return `${String(day).padStart(2, '0')}.${String(month).padStart(2, '0')}`
}

export function formatDateTime(date: Date | string | null | undefined): { dateText: string; timeText: string } {
  const d = date ? (typeof date === 'string' ? new Date(date) : date) : new Date()
  return {
    dateText: shortDateFormatter.format(d),
    timeText: timeFormatter.format(d),
  }
}

export function maskAccountNumber(raw: string | null | undefined): string {
  if (!raw) return '—'
  if (raw.includes('•')) return raw
  return raw.length > 8 ? `•••• ${raw.slice(-4)}` : raw
}
