import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatLatency(ms: number): string {
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(2)}s`
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString()
}

export function formatPercent(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return '—'
  const sign = value > 0 ? '+' : ''
  return `${sign}${value.toFixed(1)}%`
}

export async function copyToClipboard(text: string): Promise<void> {
  await navigator.clipboard.writeText(text)
}

export function formatMetric(value: number, unit: string): string {
  if (unit === 'count' || unit === 'txn') return value.toFixed(1)
  if (unit === 'usd' || unit === 'currency') return `$${value.toFixed(1)}K`
  return String(value)
}

export function formatPeriodLabel(period: string): string {
  const d = new Date(period)
  if (!Number.isNaN(d.getTime())) {
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
  }
  return period.length > 7 ? period.slice(5) : period
}

export function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}
