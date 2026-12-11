export interface DemoIndicator {
  id: string
  label: string
  geography: string
  value: number | null
  unit: string
  series?: number[]
  periods?: string[]
  status?: 'LIVE' | 'HISTORICAL' | 'STALE' | 'DEMO' | 'UNAVAILABLE' | 'NOT_CONFIGURED'
  period?: string | null
  frequency?: string
  source?: string
  sourceUrl?: string
  statusDetail?: string
}

export interface DemoDataset {
  name: string
  classification: 'illustrative-sample' | 'provider-data'
  source: string
  disclaimer: string
  periods: string[]
  indicators: DemoIndicator[]
  mode?: 'DEMO' | 'LIVE'
}

export const demoDataset: DemoDataset = {
  name: 'GlobeIntel illustrative economic sample',
  classification: 'illustrative-sample',
  source: 'Bundled GlobeIntel demo values',
  disclaimer: 'Illustrative sample values only — not verified observations, forecasts, or investment advice.',
  periods: ['Example 1', 'Example 2', 'Example 3', 'Example 4', 'Example 5', 'Example 6'],
  indicators: [
    { id: 'india-cpi', label: 'India CPI inflation', geography: 'India', value: 5.4, unit: '% y/y', series: [5.1, 5.3, 5.2, 5.6, 5.5, 5.4] },
    { id: 'global-cpi', label: 'Global CPI inflation', geography: 'Global aggregate', value: 3.2, unit: '% y/y', series: [3.4, 3.3, 3.5, 3.3, 3.1, 3.2] },
    { id: 'india-gdp', label: 'India GDP growth', geography: 'India', value: 6.5, unit: '% annual', series: [6.1, 6.3, 6.2, 6.6, 6.4, 6.5] },
    { id: 'rbi-repo', label: 'RBI policy rate', geography: 'India', value: 6.5, unit: '%', series: [6.0, 6.0, 6.25, 6.25, 6.5, 6.5] },
    { id: 'sensex', label: 'Sensex index', geography: 'India', value: 82400, unit: 'index points' },
    { id: 'usd-inr', label: 'USD / INR', geography: 'India', value: 84.2, unit: 'INR per USD' },
    { id: 'brent-oil', label: 'Brent crude oil', geography: 'Global', value: 82, unit: 'USD per barrel' },
    { id: 'us-fed-rate', label: 'US Federal funds rate', geography: 'United States', value: 4.5, unit: '%' },
    { id: 'global-gdp', label: 'Global GDP growth', geography: 'Global aggregate', value: 3.1, unit: '% annual' },
  ],
}

export const demoExpenseCategories = [
  { name: 'Housing', value: 38, color: '#8B5CF6' },
  { name: 'Food', value: 24, color: '#22D3EE' },
  { name: 'Transport', value: 18, color: '#34D399' },
  { name: 'Lifestyle', value: 12, color: '#F59E0B' },
  { name: 'Other', value: 8, color: '#64748B' },
]

export function getDemoIndicator(id: string, dataset: DemoDataset = demoDataset): DemoIndicator | undefined {
  return dataset.indicators.find((indicator) => indicator.id === id)
}

export function formatDemoValue(indicator: DemoIndicator | undefined): string {
  if (!indicator || indicator.value === null) return '—'
  const formattedValue = indicator.value.toLocaleString('en-IN', { maximumFractionDigits: 2 })
  const isPercent = indicator.unit.startsWith('%') || indicator.unit.toLowerCase().startsWith('percent')
  return `${formattedValue}${isPercent ? '%' : ''}`
}

export function formatDemoReading(indicator: DemoIndicator | undefined): string {
  if (!indicator) return '—'
  if (indicator.value === null) return '—'
  const unitDetail = indicator.unit.startsWith('%')
    ? indicator.unit.slice(1).trim()
    : indicator.unit.replace(/^percent\b/i, '').trim()
  return `${formatDemoValue(indicator)}${unitDetail ? ` ${unitDetail}` : ''}`
}
