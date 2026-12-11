import { create } from 'zustand'
import { demoDataset, type DemoDataset, type DemoIndicator } from '../data/demoData'

interface EconomicApiResponse {
  classification: string
  disclaimer: string
  available_count: number
  indicators: Array<{
    id: string
    label: string
    geography: string
    value: number | null
    unit: string
    period: string | null
    frequency: string
    status: DemoIndicator['status']
    status_detail: string
    source: string
    source_url: string
    series: number[]
    periods: string[]
  }>
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

interface DemoDataState {
  data: DemoDataset | null
  mode: 'NONE' | 'DEMO' | 'LIVE'
  loading: boolean
  feedback: { kind: 'success' | 'error'; message: string } | null
  loadDemoData: () => Promise<void>
  loadLiveData: () => Promise<void>
  clearFeedback: () => void
}

export const useDemoDataStore = create<DemoDataState>((set) => ({
  data: null,
  mode: 'NONE',
  loading: false,
  feedback: null,
  loadDemoData: async () => {
    set({ loading: true, feedback: null })
    try {
      if (demoDataset.indicators.length === 0 || demoDataset.periods.length === 0) {
        throw new Error('The bundled demo dataset is empty.')
      }

      set({
        data: demoDataset,
        mode: 'DEMO',
        loading: false,
        feedback: {
          kind: 'success',
          message: `Loaded ${demoDataset.indicators.length} illustrative indicators for India and global markets. These are sample values, not verified observations.`,
        },
      })
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to load the illustrative demo dataset.'
      set({
        loading: false,
        feedback: { kind: 'error', message },
      })
    }
  },
  loadLiveData: async () => {
    set({ loading: true, feedback: null })
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/economic/dashboard`)
      if (!response.ok) {
        const detail = await response.text()
        throw new Error(`Economic data API returned ${response.status}${detail ? `: ${detail}` : ''}`)
      }

      const payload = await response.json() as EconomicApiResponse
      if (!Array.isArray(payload.indicators) || payload.available_count === 0) {
        throw new Error('No provider observations are available yet. Start the backend and wait for ingestion; DEMO data was not used as a fallback.')
      }

      const indicators: DemoIndicator[] = payload.indicators.map((item) => ({
        id: item.id,
        label: item.label,
        geography: item.geography,
        value: typeof item.value === 'number' && Number.isFinite(item.value) ? item.value : null,
        unit: item.unit,
        series: item.series,
        periods: item.periods,
        status: item.status,
        period: item.period,
        frequency: item.frequency,
        source: item.source,
        sourceUrl: item.source_url,
        statusDetail: item.status_detail,
      }))
      const liveDataset: DemoDataset = {
        name: 'GlobeIntel provider data',
        classification: 'provider-data',
        source: 'Official provider APIs; see indicator-level attribution.',
        disclaimer: payload.disclaimer,
        periods: [...new Set(indicators.flatMap((indicator) => indicator.periods ?? []))],
        indicators,
        mode: 'LIVE',
      }
      set({
        data: liveDataset,
        mode: 'LIVE',
        loading: false,
        feedback: {
          kind: 'success',
          message: `Loaded ${payload.available_count} stored provider series. Each series shows its own LIVE, HISTORICAL, STALE, or unavailable status.`,
        },
      })
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to load provider data.'
      set({
        loading: false,
        feedback: { kind: 'error', message },
      })
    }
  },
  clearFeedback: () => set({ feedback: null }),
}))
