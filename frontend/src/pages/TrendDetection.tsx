import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, Download, RefreshCw, TrendingDown, TrendingUp } from 'lucide-react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { apiRequest } from '../services/api'

interface TrendObservation {
  period: string
  value: number
  unit: string
  published_at: string | null
  retrieved_at: string
}

interface TrendSeries {
  id: string
  label: string
  geography: string
  frequency: string
  unit: string
  source: string
  source_url: string
  availability: string
  status: string
  status_detail: string
  latest_period: string | null
  latest_value: number | null
  trend: {
    direction: 'rising' | 'falling' | 'unchanged'
    from_period: string
    to_period: string
    change: number
    change_unit: string
  } | null
  classification: 'historical-observations'
  observations: TrendObservation[]
}

interface TrendsResponse {
  data_classification: 'historical-observations'
  forecast_included: false
  disclaimer: string
  series: TrendSeries[]
}

const RANGE_OPTIONS = [12, 36, 500]

function formatValue(value: number, unit: string): string {
  return `${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(value)} ${unit}`
}

function exportObservations(series: TrendSeries): void {
  const rows = [
    ['series', 'period', 'value', 'unit', 'classification', 'source'],
    ...series.observations.map((observation) => [
      series.label,
      observation.period,
      String(observation.value),
      observation.unit,
      'historical-observation',
      series.source,
    ]),
  ]
  const csv = rows.map((row) => row.map((field) => `"${field.replaceAll('"', '""')}"`).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${series.id}-historical-observations.csv`
  anchor.click()
  URL.revokeObjectURL(url)
}

export function TrendDetection() {
  const [result, setResult] = useState<TrendsResponse | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [range, setRange] = useState(36)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let active = true
    void apiRequest<TrendsResponse>('/analysis/trends?limit=500')
      .then((response) => {
        if (active) {
          setResult(response)
          setError('')
        }
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load stored economic observations.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [reload])

  const selected = result?.series.find((series) => series.id === selectedId)
    ?? result?.series.find((series) => series.observations.length > 0)
    ?? result?.series[0]
  const observations = useMemo(
    () => selected?.observations.slice(-range) ?? [],
    [selected, range],
  )

  return (
    <main className="analysis-page">
      <header className="analysis-heading">
        <div>
          <span className="eyebrow muted">OBSERVED ECONOMIC DATA</span>
          <h1>Economic Trend Detection</h1>
          <p>Explore changes calculated from stored observations. No forecasts are included.</p>
        </div>
        <div className="analysis-heading-actions">
          <label className="analysis-select-label" htmlFor="trend-series">Indicator</label>
          <select
            id="trend-series"
            className="analysis-select"
            value={selected?.id ?? ''}
            onChange={(event) => setSelectedId(event.target.value)}
            disabled={!result?.series.length}
          >
            {result?.series.map((series) => <option key={series.id} value={series.id}>{series.label}</option>)}
          </select>
        </div>
      </header>

      {error && (
        <section className="analysis-notice error" role="alert">
          <AlertCircle size={17} />
          <span>{error}</span>
          <button className="glass-button" onClick={() => { setLoading(true); setReload((value) => value + 1) }}>
            <RefreshCw size={14} /> Retry
          </button>
        </section>
      )}

      {loading && <section className="analysis-state glass" aria-live="polite">Loading stored observations...</section>}

      {!loading && !error && !selected && (
        <section className="analysis-state glass">
          No economic series are configured in the database. No sample values are substituted.
        </section>
      )}

      {!loading && !error && selected && (
        <>
          {selected.observations.length === 0 ? (
            <section className="analysis-state glass">
              <AlertCircle size={20} />
              <div><b>No stored observations for {selected.label}</b><span>{selected.status_detail || 'Data is unavailable; this view does not use illustrative values.'}</span></div>
            </section>
          ) : (
            <>
              <section className="analysis-metrics">
                <article className="metric-card glass">
                  <span className="metric-icon violet"><TrendingUp size={17} /></span>
                  <div className="metric-content"><span>Latest observation</span><strong>{selected.latest_value === null ? '—' : formatValue(selected.latest_value, selected.unit)}</strong></div>
                  <small>{selected.latest_period ?? 'Period unavailable'}</small>
                </article>
                <article className="metric-card glass">
                  <span className={`metric-icon ${selected.trend?.direction === 'falling' ? 'cyan' : 'green'}`}>
                    {selected.trend?.direction === 'falling' ? <TrendingDown size={17} /> : <TrendingUp size={17} />}
                  </span>
                  <div className="metric-content"><span>Adjacent-observation change</span><strong>
                    {selected.trend ? `${selected.trend.change > 0 ? '+' : ''}${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(selected.trend.change)} ${selected.trend.change_unit}` : 'Not enough data'}
                  </strong></div>
                  <small>{selected.trend ? `${selected.trend.from_period} to ${selected.trend.to_period}` : 'Requires two observations'}</small>
                </article>
                <article className="metric-card glass">
                  <span className="metric-icon cyan"><RefreshCw size={17} /></span>
                  <div className="metric-content"><span>Stored observations</span><strong>{selected.observations.length}</strong></div>
                  <small>{selected.frequency} · {selected.geography}</small>
                </article>
              </section>

              <section className="panel glass trend-chart-panel">
                <div className="analysis-panel-heading">
                  <div><span className="eyebrow muted">HISTORICAL OBSERVATIONS</span><h2>{selected.label}</h2></div>
                  <div className="analysis-panel-actions">
                    <div className="range-tabs" aria-label="Chart range">
                      {RANGE_OPTIONS.map((count) => (
                        <button key={count} className={range === count ? 'active' : ''} onClick={() => setRange(count)}>
                          {count === 500 ? 'All' : `${count} pts`}
                        </button>
                      ))}
                    </div>
                    <button className="glass-button" onClick={() => exportObservations(selected)}><Download size={14} /> CSV</button>
                  </div>
                </div>
                {observations.length ? (
                  <div className="analysis-chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={observations} margin={{ top: 10, right: 12, left: 4, bottom: 4 }}>
                        <CartesianGrid stroke="rgba(148,163,184,.09)" vertical={false} />
                        <XAxis dataKey="period" tick={{ fill: '#7F899F', fontSize: 10 }} tickLine={false} axisLine={false} minTickGap={28} />
                        <YAxis tick={{ fill: '#7F899F', fontSize: 10 }} tickLine={false} axisLine={false} width={54} domain={['auto', 'auto']} />
                        <Tooltip
                          contentStyle={{ background: '#11162B', border: '1px solid rgba(148,163,184,.2)', borderRadius: 10, color: '#F4F7FF' }}
                          formatter={(value) => [formatValue(Number(value), selected.unit), 'Observed']}
                          labelStyle={{ color: '#A78BFA', marginBottom: 4 }}
                        />
                        <ReferenceLine y={0} stroke="rgba(148,163,184,.18)" />
                        <Line type="monotone" dataKey="value" stroke="#A78BFA" strokeWidth={2.5} dot={false} activeDot={{ r: 5, fill: '#22D3EE', stroke: '#070A18', strokeWidth: 2 }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                ) : <p className="analysis-chart-empty">No values in this series.</p>}
                <p className="analysis-disclaimer">{result?.disclaimer}</p>
              </section>

              <section className="panel glass analysis-provenance">
                <div><span className="eyebrow muted">DATA PROVENANCE</span><b>{selected.source} · {selected.status}</b><span>{selected.status_detail}</span></div>
                <a href={selected.source_url} target="_blank" rel="noreferrer">View source</a>
                <small>Latest retrieval: {selected.observations[selected.observations.length - 1]?.retrieved_at ?? 'not recorded'}</small>
              </section>
            </>
          )}
        </>
      )}
    </main>
  )
}
