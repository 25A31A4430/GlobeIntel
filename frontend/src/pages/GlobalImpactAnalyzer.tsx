import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { AlertCircle, RefreshCw, SlidersHorizontal } from 'lucide-react'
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

type ScenarioType = 'oil_price' | 'us_fed_rate' | 'trade_disruption' | 'tariff'

interface ImpactObservation {
  period: string
  value: number
  unit: string
  retrieved_at: string
}

interface ImpactSeries {
  id: string
  label: string
  geography: string
  frequency: string
  unit: string
  source: string
  source_url: string
  status: string
  status_detail: string
  latest_period: string | null
  latest_value: number | null
  observations: ImpactObservation[]
}

interface TransmissionChannel {
  scenario_type: ScenarioType
  label: string
  pathway: string
  related_series: string[]
}

interface ImpactContext {
  data_classification: 'historical-observations'
  forecast_included: false
  channels_classification: string
  channels_disclaimer: string
  transmission_channels: TransmissionChannel[]
  series: ImpactSeries[]
}

interface ImpactScenarioResult {
  data_classification: 'hypothetical-scenario'
  forecast_included: false
  scenario_label: string
  inputs: {
    scenario_type: ScenarioType
    relative_shock_change_percent: number
    monthly_exposed_spend_inr: number
    assumed_pass_through_percent: number
  }
  additional_monthly_amount_inr: number
  formula: string
  context_observations: Array<{
    series_id: string
    label: string
    period: string | null
    value: number | null
    unit: string
    source: string
    source_url: string
    classification: 'historical-observation' | 'unavailable'
  }>
  disclaimer: string
}

const SCENARIOS: Array<{ value: ScenarioType; label: string }> = [
  { value: 'oil_price', label: 'Global oil-price shock' },
  { value: 'us_fed_rate', label: 'US Federal Reserve rate change' },
  { value: 'trade_disruption', label: 'Conflict or trade disruption' },
  { value: 'tariff', label: 'Tariff change' },
]

const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })

export function GlobalImpactAnalyzer() {
  const [context, setContext] = useState<ImpactContext | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [scenarioType, setScenarioType] = useState<ScenarioType>('oil_price')
  const [relativeShock, setRelativeShock] = useState('')
  const [exposedSpend, setExposedSpend] = useState('')
  const [passThrough, setPassThrough] = useState('')
  const [scenarioResult, setScenarioResult] = useState<ImpactScenarioResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [calculating, setCalculating] = useState(false)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let active = true
    void apiRequest<ImpactContext>('/analysis/global-impact?limit=36')
      .then((response) => {
        if (active) {
          setContext(response)
          setError('')
        }
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load stored global and India observations.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [reload])

  const selectedSeries = context?.series.find((series) => series.id === selectedId)
    ?? context?.series.find((series) => series.observations.length > 0)
    ?? context?.series[0]
  const selectedChannel = context?.transmission_channels.find((channel) => channel.scenario_type === scenarioType)
  const relatedSeries = useMemo(() => {
    const relatedIds = new Set(selectedChannel?.related_series ?? [])
    return context?.series.filter((series) => relatedIds.has(series.id)) ?? []
  }, [context, selectedChannel])

  const submitScenario = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setCalculating(true)
    setScenarioResult(null)
    try {
      const result = await apiRequest<ImpactScenarioResult>('/analysis/global-impact/scenario', {
        method: 'POST',
        body: JSON.stringify({
          scenario_type: scenarioType,
          relative_shock_change_percent: Number(relativeShock),
          monthly_exposed_spend_inr: Number(exposedSpend),
          assumed_pass_through_percent: Number(passThrough),
        }),
      })
      setScenarioResult(result)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to calculate this hypothetical scenario.')
    } finally {
      setCalculating(false)
    }
  }

  return (
    <main className="analysis-page global-impact-page">
      <header className="analysis-heading">
        <div>
          <span className="eyebrow muted">GLOBAL SHOCKS · INDIA TRANSMISSION</span>
          <h1>Global-to-India Impact Analyzer</h1>
          <p>Inspect available observed context, then explore a scenario using assumptions you provide.</p>
        </div>
      </header>

      {error && (
        <section className="analysis-notice error" role="alert">
          <AlertCircle size={17} /><span>{error}</span>
          <button className="glass-button" onClick={() => { setLoading(true); setReload((value) => value + 1) }}>
            <RefreshCw size={14} /> Retry data
          </button>
        </section>
      )}
      {loading && <section className="analysis-state glass" aria-live="polite">Loading stored global and India observations...</section>}

      {!loading && context && (
        <>
          <section className="impact-series-grid">
            {context.series.map((series) => (
              <button
                type="button"
                key={series.id}
                className={`panel glass impact-series-card ${series.id === selectedSeries?.id ? 'active' : ''}`}
                onClick={() => setSelectedId(series.id)}
                aria-pressed={series.id === selectedSeries?.id}
              >
                <span>{series.geography} · {series.frequency}</span>
                <b>{series.label}</b>
                <strong>{series.latest_value === null ? 'No stored value' : `${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(series.latest_value)} ${series.unit}`}</strong>
                <small>{series.latest_period ?? series.status}</small>
              </button>
            ))}
          </section>

          <section className="impact-evidence-grid">
            <article className="panel glass impact-observation-panel">
              <div className="analysis-panel-heading">
                <div><span className="eyebrow muted">HISTORICAL OBSERVATIONS</span><h2>{selectedSeries?.label ?? 'Stored indicators'}</h2></div>
                <span className="impact-status">{selectedSeries?.status ?? 'UNAVAILABLE'}</span>
              </div>
              {selectedSeries?.observations.length ? (
                <div className="impact-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={selectedSeries.observations} margin={{ top: 10, right: 12, left: 3, bottom: 4 }}>
                      <CartesianGrid stroke="rgba(148,163,184,.08)" vertical={false} />
                      <XAxis dataKey="period" tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} minTickGap={24} />
                      <YAxis tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} width={48} domain={['auto', 'auto']} />
                      <Tooltip
                        contentStyle={{ background: '#11162B', border: '1px solid rgba(148,163,184,.2)', borderRadius: 9, color: '#F4F7FF' }}
                        formatter={(value) => [`${Number(value).toLocaleString('en-IN')} ${selectedSeries.unit}`, 'Observed']}
                      />
                      <Line type="monotone" dataKey="value" stroke="#22D3EE" strokeWidth={2.25} dot={false} activeDot={{ r: 4, fill: '#A78BFA' }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="impact-unavailable"><AlertCircle size={18} /><div><b>No stored observations</b><span>{selectedSeries?.status_detail ?? 'No value is available for this indicator.'}</span></div></div>
              )}
              {selectedSeries && (
                <div className="impact-source-row">
                  <span>{selectedSeries.source} · {selectedSeries.latest_period ?? 'no latest period'}</span>
                  <a href={selectedSeries.source_url} target="_blank" rel="noreferrer">Source</a>
                </div>
              )}
            </article>

            <article className="panel glass impact-channels">
              <div className="analysis-panel-heading">
                <div><span className="eyebrow muted">QUALITATIVE CHANNELS</span><h2>Possible transmission paths</h2></div>
                <SlidersHorizontal size={17} />
              </div>
              <div className="impact-channel-tabs">
                {SCENARIOS.map((scenario) => (
                  <button
                    key={scenario.value}
                    className={scenarioType === scenario.value ? 'active' : ''}
                    onClick={() => { setScenarioType(scenario.value); setScenarioResult(null) }}
                  >
                    {scenario.label}
                  </button>
                ))}
              </div>
              <p>{selectedChannel?.pathway}</p>
              <small>{context.channels_disclaimer}</small>
              <div className="impact-related-series">
                {relatedSeries.map((series) => (
                  <button key={series.id} onClick={() => setSelectedId(series.id)}>
                    {series.label} · {series.latest_period ? `${series.latest_period} observed` : 'unavailable'}
                  </button>
                ))}
              </div>
            </article>
          </section>

          <section className="panel glass impact-scenario-panel">
            <div className="analysis-panel-heading">
              <div><span className="eyebrow muted">USER-DEFINED SENSITIVITY</span><h2>Hypothetical monthly cost change</h2></div>
              <span className="scenario-badge">NOT A FORECAST</span>
            </div>
            <p className="impact-scenario-intro">All three numbers below are assumptions you enter. The result is simple arithmetic, not an estimated economic effect.</p>
            <form className="impact-scenario-form" onSubmit={(event) => void submitScenario(event)}>
              <label>Scenario
                <select value={scenarioType} onChange={(event) => { setScenarioType(event.target.value as ScenarioType); setScenarioResult(null) }}>
                  {SCENARIOS.map((scenario) => <option key={scenario.value} value={scenario.value}>{scenario.label}</option>)}
                </select>
              </label>
              <label>Monthly exposed spend (INR)
                <input type="number" min="0" max="100000000" step="0.01" value={exposedSpend} onChange={(event) => setExposedSpend(event.target.value)} required />
              </label>
              <label>Relative global shock change (%)
                <input type="number" min="-100" max="500" step="0.1" value={relativeShock} onChange={(event) => setRelativeShock(event.target.value)} required />
              </label>
              <label>Assumed pass-through (%)
                <input type="number" min="0" max="100" step="0.1" value={passThrough} onChange={(event) => setPassThrough(event.target.value)} required />
              </label>
              <button className="glass-button primary" type="submit" disabled={calculating}>{calculating ? 'Calculating...' : 'Calculate scenario'}</button>
            </form>

            {scenarioResult && (
              <div className="impact-scenario-result" role="status">
                <div><span>Hypothetical monthly change</span><strong>{money.format(scenarioResult.additional_monthly_amount_inr)}</strong></div>
                <p>{scenarioResult.formula}</p>
                <p>{scenarioResult.disclaimer}</p>
                <div className="impact-context-observations">
                  <b>Related stored context</b>
                  {scenarioResult.context_observations.map((observation) => (
                    <span key={observation.series_id}>
                      {observation.label}: {observation.period && observation.value !== null ? `${observation.value} ${observation.unit} · ${observation.period}` : 'No stored value'}
                      {' · '}{observation.source}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </section>
        </>
      )}
    </main>
  )
}
