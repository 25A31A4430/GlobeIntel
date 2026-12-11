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

interface EventObservation {
  period: string
  value: number
  unit: string
  phase: 'before' | 'during' | 'after'
  retrieved_at: string
}

interface EventSeries {
  id: string
  label: string
  geography: string
  unit: string
  frequency: string
  source: string
  source_url: string
  status: string
  status_detail: string
  phases: Record<'before' | 'during' | 'after', EventObservation | null>
  observations: EventObservation[]
}

interface HistoricalEvent {
  id: string
  label: string
  start_year: number
  end_year: number
  window_start_year: number
  window_end_year: number
  description: string
  precision_note: string
  series: EventSeries[]
}

interface TimeMachineResponse {
  data_classification: 'historical-observations'
  forecast_included: false
  events: HistoricalEvent[]
  disclaimer: string
}

const SERIES_COLORS = ['#A78BFA', '#22D3EE', '#34D399', '#FBBF24']
const PHASES = [
  { id: 'before', label: 'Before event' },
  { id: 'during', label: 'Event window' },
  { id: 'after', label: 'Later observations' },
] as const

function formatObservation(observation: EventObservation | null, unit: string): string {
  return observation ? `${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(observation.value)} ${unit}` : 'No stored value'
}

export function EconomicTimeMachine() {
  const [result, setResult] = useState<TimeMachineResponse | null>(null)
  const [selectedEventId, setSelectedEventId] = useState('')
  const [visibleSeriesIds, setVisibleSeriesIds] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let active = true
    void apiRequest<TimeMachineResponse>('/analysis/time-machine')
      .then((response) => {
        if (active) {
          setResult(response)
          setVisibleSeriesIds(response.events[0]?.series.map((series) => series.id) ?? [])
          setError('')
        }
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load stored historical observations.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [reload])

  const selectedEvent = result?.events.find((event) => event.id === selectedEventId) ?? result?.events[0]
  const visibleSeries = selectedEvent?.series.filter((series) => visibleSeriesIds.includes(series.id)) ?? []
  const chartData = useMemo(() => {
    const periods = new Map<string, Record<string, string | number>>()
    for (const series of visibleSeries) {
      for (const observation of series.observations) {
        const row = periods.get(observation.period) ?? { period: observation.period }
        row[series.id] = observation.value
        periods.set(observation.period, row)
      }
    }
    return [...periods.values()].sort((a, b) => String(a.period).localeCompare(String(b.period)))
  }, [visibleSeries])

  const selectEvent = (eventId: string) => {
    setSelectedEventId(eventId)
    const event = result?.events.find((item) => item.id === eventId)
    setVisibleSeriesIds(event?.series.map((series) => series.id) ?? [])
  }

  const toggleSeries = (seriesId: string) => {
    setVisibleSeriesIds((current) => current.includes(seriesId)
      ? current.filter((id) => id !== seriesId)
      : [...current, seriesId])
  }

  return (
    <main className="analysis-page time-machine-page">
      <header className="analysis-heading">
        <div>
          <span className="eyebrow muted">HISTORICAL ECONOMIC WINDOWS</span>
          <h1>Economic Time Machine</h1>
          <p>Travel across past events and inspect what the stored annual series recorded before, during, and afterward.</p>
        </div>
      </header>

      {error && (
        <section className="analysis-notice error" role="alert">
          <AlertCircle size={17} /><span>{error}</span>
          <button className="glass-button" onClick={() => { setLoading(true); setReload((value) => value + 1) }}>
            <RefreshCw size={14} /> Retry
          </button>
        </section>
      )}
      {loading && <section className="analysis-state glass" aria-live="polite">Loading stored historical observations...</section>}
      {!loading && !error && result && !selectedEvent && (
        <section className="analysis-state glass">No historical event windows are configured.</section>
      )}

      {!loading && !error && result && selectedEvent && (
        <>
          <section className="time-machine-events" aria-label="Historical events">
            {result.events.map((event) => (
              <button
                type="button"
                key={event.id}
                className={`panel glass time-event-card ${selectedEvent.id === event.id ? 'active' : ''}`}
                onClick={() => selectEvent(event.id)}
                aria-pressed={selectedEvent.id === event.id}
              >
                <span>{event.start_year}{event.end_year !== event.start_year ? `–${event.end_year}` : ''}</span>
                <b>{event.label}</b>
                <small>{event.window_start_year}–{event.window_end_year} observed window</small>
              </button>
            ))}
          </section>

          <section className="panel glass time-event-overview">
            <div className="analysis-panel-heading">
              <div><span className="eyebrow muted">OBSERVED WINDOW · {selectedEvent.start_year}{selectedEvent.end_year !== selectedEvent.start_year ? `–${selectedEvent.end_year}` : ''}</span><h2>{selectedEvent.label}</h2></div>
              <span className="scenario-badge">HISTORICAL ONLY</span>
            </div>
            <p>{selectedEvent.description}</p>
            <div className="time-range-track">
              <span>{selectedEvent.window_start_year}</span>
              <div>
                <small>{selectedEvent.window_start_year}–{selectedEvent.start_year - 1} · before</small>
                <i />
                <strong>{selectedEvent.start_year}–{selectedEvent.end_year} · event window</strong>
                <i />
                <small>{selectedEvent.end_year + 1}–{selectedEvent.window_end_year} · later records</small>
              </div>
              <span>{selectedEvent.window_end_year}</span>
            </div>
            <p className="time-precision-note"><AlertCircle size={14} />{selectedEvent.precision_note}</p>
          </section>

          <section className="panel glass time-chart-panel">
            <div className="analysis-panel-heading">
              <div><span className="eyebrow muted">STORED ANNUAL OBSERVATIONS</span><h2>Growth and inflation around the event</h2></div>
              <div className="time-series-toggles">
                {selectedEvent.series.map((series, index) => (
                  <button
                    type="button"
                    key={series.id}
                    className={visibleSeriesIds.includes(series.id) ? 'active' : ''}
                    onClick={() => toggleSeries(series.id)}
                    aria-pressed={visibleSeriesIds.includes(series.id)}
                  >
                    <i style={{ backgroundColor: SERIES_COLORS[index % SERIES_COLORS.length] }} />{series.label}
                  </button>
                ))}
              </div>
            </div>
            {chartData.length ? (
              <div className="time-history-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 10, right: 12, left: 3, bottom: 4 }}>
                    <CartesianGrid stroke="rgba(148,163,184,.08)" vertical={false} />
                    <XAxis dataKey="period" tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} />
                    <YAxis tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} width={48} domain={['auto', 'auto']} />
                    <Tooltip
                      contentStyle={{ background: '#11162B', border: '1px solid rgba(148,163,184,.2)', borderRadius: 9, color: '#F4F7FF' }}
                      labelStyle={{ color: '#C4B5FD' }}
                      formatter={(value, name) => {
                        const series = selectedEvent.series.find((item) => item.id === name)
                        return [`${Number(value).toFixed(2)} ${series?.unit ?? ''}`, series?.label ?? name]
                      }}
                    />
                    {visibleSeries.map((series) => {
                      const originalIndex = selectedEvent.series.findIndex((item) => item.id === series.id)
                      return <Line key={series.id} type="monotone" dataKey={series.id} name={series.id} stroke={SERIES_COLORS[originalIndex % SERIES_COLORS.length]} strokeWidth={2.2} dot={{ r: 2.5 }} activeDot={{ r: 5 }} connectNulls={false} />
                    })}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : <p className="time-chart-empty">Select at least one series with stored values to show the historical chart.</p>}
            <p className="analysis-disclaimer">{result.disclaimer}</p>
          </section>

          <section className="time-phase-grid">
            {PHASES.map((phase) => (
              <article className="panel glass time-phase-card" key={phase.id}>
                <span className="eyebrow muted">{phase.label.toUpperCase()}</span>
                {selectedEvent.series.map((series) => (
                  <div className="time-phase-reading" key={series.id}>
                    <span>{series.label}</span>
                    <b>{formatObservation(series.phases[phase.id], series.unit)}</b>
                    <small>{series.phases[phase.id]?.period ?? 'No observation in this phase'}</small>
                  </div>
                ))}
              </article>
            ))}
          </section>

          <section className="panel glass time-source-list">
            <span className="eyebrow muted">SERIES AND SOURCES</span>
            {selectedEvent.series.map((series) => (
              <div key={series.id}>
                <span><b>{series.label}</b> · {series.source} · {series.status}</span>
                <a href={series.source_url} target="_blank" rel="noreferrer">Source</a>
              </div>
            ))}
          </section>
        </>
      )}
    </main>
  )
}
