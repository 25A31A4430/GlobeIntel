import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, RefreshCw } from 'lucide-react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { apiRequest } from '../services/api'

interface SectorObservation {
  period: string
  value: number
  unit: string
  published_at: string | null
  retrieved_at: string
}

interface Sector {
  id: string
  label: string
  series_id: string | null
  note: string
  availability: 'available' | 'unavailable'
  latest_value: number | null
  latest_period: string | null
  unit: string | null
  source: string | null
  source_url: string | null
  status?: string
  status_detail: string
  observations: SectorObservation[]
}

interface SectorResponse {
  data_classification: 'historical-observations'
  forecast_included: false
  measure: string
  sectors: Sector[]
  disclaimer: string
}

function sectorTone(sector: Sector): string {
  if (sector.latest_value === null) return 'unavailable'
  if (sector.latest_value < 0) return 'negative'
  if (sector.latest_value === 0) return 'neutral'
  return 'positive'
}

export function SectorAnalysis() {
  const [result, setResult] = useState<SectorResponse | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let active = true
    void apiRequest<SectorResponse>('/analysis/sectors?limit=36')
      .then((response) => {
        if (active) {
          setResult(response)
          setError('')
        }
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load stored sector observations.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [reload])

  const selected = result?.sectors.find((sector) => sector.id === selectedId)
    ?? result?.sectors.find((sector) => sector.availability === 'available')
    ?? result?.sectors[0]
  const observedCount = useMemo(
    () => result?.sectors.filter((sector) => sector.availability === 'available').length ?? 0,
    [result],
  )

  return (
    <main className="analysis-page sector-analysis-page">
      <header className="analysis-heading">
        <div>
          <span className="eyebrow muted">ANNUAL SECTOR INDICATORS</span>
          <h1>Sector-Wise Economic Analysis</h1>
          <p>Historical value-added growth indicators sourced from stored observations. Missing sectors remain unfilled.</p>
        </div>
        {result && <div className="relationship-method">{observedCount} of {result.sectors.length} sectors have stored sector-specific values</div>}
      </header>

      {error && (
        <section className="analysis-notice error" role="alert">
          <AlertCircle size={17} /><span>{error}</span>
          <button className="glass-button" onClick={() => { setLoading(true); setReload((value) => value + 1) }}>
            <RefreshCw size={14} /> Retry
          </button>
        </section>
      )}
      {loading && <section className="analysis-state glass" aria-live="polite">Loading stored sector observations...</section>}
      {!loading && !error && result && (
        <>
          <section className="panel glass sector-heatmap-panel">
            <div className="analysis-panel-heading">
              <div><span className="eyebrow muted">OBSERVED ANNUAL GROWTH</span><h2>Sector indicator map</h2></div>
              <div className="sector-heat-legend"><i className="negative" />Contraction <i className="positive" />Growth <i className="unavailable" />Unavailable</div>
            </div>
            <p className="analysis-disclaimer">{result.measure}</p>
            <div className="sector-heatmap">
              {result.sectors.map((sector) => (
                <button
                  type="button"
                  key={sector.id}
                  className={`sector-heat-cell ${sectorTone(sector)} ${selected?.id === sector.id ? 'active' : ''}`}
                  onClick={() => setSelectedId(sector.id)}
                  aria-pressed={selected?.id === sector.id}
                >
                  <span>{sector.label}</span>
                  <strong>{sector.latest_value === null ? 'No data' : `${sector.latest_value > 0 ? '+' : ''}${sector.latest_value.toFixed(2)}%`}</strong>
                  <small>{sector.latest_period ?? 'No stored period'}</small>
                </button>
              ))}
            </div>
          </section>

          {selected && (
            <section className="panel glass sector-detail-panel">
              <div className="analysis-panel-heading">
                <div><span className="eyebrow muted">HISTORICAL OBSERVATIONS · {selected.status ?? selected.availability.toUpperCase()}</span><h2>{selected.label}</h2></div>
                {selected.source_url && <a className="sector-source-link" href={selected.source_url} target="_blank" rel="noreferrer">Source: {selected.source}</a>}
              </div>
              {selected.observations.length > 0 ? (
                <div className="sector-history-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={selected.observations} margin={{ top: 10, right: 12, left: 3, bottom: 4 }}>
                      <CartesianGrid stroke="rgba(148,163,184,.08)" vertical={false} />
                      <XAxis dataKey="period" tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} minTickGap={24} />
                      <YAxis tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} width={48} domain={['auto', 'auto']} />
                      <Tooltip
                        contentStyle={{ background: '#11162B', border: '1px solid rgba(148,163,184,.2)', borderRadius: 9, color: '#F4F7FF' }}
                        formatter={(value) => [`${Number(value).toFixed(2)} ${selected.unit}`, 'Observed']}
                      />
                      <Line type="monotone" dataKey="value" stroke="#A78BFA" strokeWidth={2.25} dot={false} activeDot={{ r: 4, fill: '#22D3EE' }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="sector-unavailable"><AlertCircle size={18} /><div><b>No sector-specific observations are connected</b><span>{selected.status_detail}</span></div></div>
              )}
              <p className="analysis-disclaimer">{result.disclaimer}</p>
            </section>
          )}
        </>
      )}
    </main>
  )
}
