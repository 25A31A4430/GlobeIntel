import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, RefreshCw } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import ReactFlow, {
  Background,
  Controls,
  Handle,
  MarkerType,
  Position,
  useEdgesState,
  useNodesState,
  type Edge,
  type Node,
  type NodeProps,
} from 'reactflow'
import 'reactflow/dist/style.css'
import { apiRequest } from '../services/api'

interface RelationshipNode {
  id: string
  label: string
  geography: string
  frequency: 'annual' | 'monthly'
  unit: string
  source: string
  source_url: string
  status: string
  status_detail: string
  observation_count: number
}

interface LagResult {
  lag: number
  correlation: number
  overlap_count: number
  series_a_period_start: string
  series_a_period_end: string
  series_b_period_start: string
  series_b_period_end: string
}

interface RelationshipEdge {
  id: string
  series_a_id: string
  series_b_id: string
  from_id: string
  to_id: string
  correlation: number
  lag: number
  lag_unit: string
  overlap_count: number
  series_a_period_start: string
  series_a_period_end: string
  series_b_period_start: string
  series_b_period_end: string
  explanation: string
  series_a_source: string
  series_a_source_url: string
  series_b_source: string
  series_b_source_url: string
  lag_results: LagResult[]
}

interface RelationshipsResponse {
  data_classification: 'historical-observations'
  forecast_included: false
  method: string
  minimum_overlap: number
  max_lag: number
  nodes: RelationshipNode[]
  edges: RelationshipEdge[]
  excluded_series: Array<{ id: string; label: string; reason: string; observation_count: number }>
  disclaimer: string
}

interface FlowNodeData {
  label: string
  detail: string
}

interface FlowEdgeData {
  relationshipId: string
}

type RelationshipFlowNode = Node<FlowNodeData>
type RelationshipFlowEdge = Edge<FlowEdgeData>

function SeriesNodeView({ data }: NodeProps<FlowNodeData>) {
  return (
    <div className="relationship-node">
      <Handle type="target" position={Position.Left} />
      <b>{data.label}</b>
      <span>{data.detail}</span>
      <Handle type="source" position={Position.Right} />
    </div>
  )
}

const NODE_TYPES = { series: SeriesNodeView }
const EDGE_TYPES = {}

function createGraphNodes(series: RelationshipNode[]): RelationshipFlowNode[] {
  return series.map((item, index) => ({
    id: item.id,
    type: 'series',
    position: { x: 65 + (index % 2) * 330, y: 48 + Math.floor(index / 2) * 150 },
    data: { label: item.label, detail: `${item.geography} · ${item.frequency} · ${item.observation_count} obs.` },
    style: {
      width: 235,
      minHeight: 72,
      borderRadius: 12,
      border: '1px solid rgba(167,139,250,.42)',
      background: 'linear-gradient(145deg,rgba(37,34,72,.96),rgba(14,20,43,.96))',
      color: '#F4F7FF',
      boxShadow: '0 10px 24px rgba(0,0,0,.24)',
      padding: '12px 14px',
      fontSize: 12,
      fontWeight: 700,
    },
  }))
}

function createGraphEdges(records: RelationshipEdge[]): RelationshipFlowEdge[] {
  return records.map((record) => {
    const color = record.correlation >= 0 ? '#34D399' : '#FB7185'
    const lagText = record.lag === 0 ? 'lag 0' : `${Math.abs(record.lag)} ${record.lag_unit} lag`
    return {
      id: `relationship-${record.id}`,
      source: record.from_id,
      target: record.to_id,
      type: 'smoothstep',
      label: `r ${record.correlation.toFixed(2)} · ${lagText}`,
      data: { relationshipId: record.id },
      markerEnd: { type: MarkerType.ArrowClosed, color },
      style: { stroke: color, strokeWidth: 2 },
      labelStyle: { fill: '#D8DEEB', fontSize: 10 },
      labelBgStyle: { fill: '#11162B', fillOpacity: 0.94 },
      labelBgPadding: [6, 3],
    }
  })
}

export function RelationshipAnalyzer() {
  const [result, setResult] = useState<RelationshipsResponse | null>(null)
  const [nodes, setNodes, onNodesChange] = useNodesState<FlowNodeData>([])
  const [edges, setEdges, onEdgesChange] = useEdgesState<FlowEdgeData>([])
  const [selectedEdgeId, setSelectedEdgeId] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let active = true
    void apiRequest<RelationshipsResponse>('/analysis/relationships?minimum_overlap=8&max_lag=5')
      .then((response) => {
        if (!active) return
        setResult(response)
        setNodes(createGraphNodes(response.nodes))
        setEdges(createGraphEdges(response.edges))
        setSelectedEdgeId(response.edges[0]?.id ?? '')
        setError('')
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load stored economic relationships.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [reload, setEdges, setNodes])

  const selectedEdge = useMemo(
    () => result?.edges.find((edge) => edge.id === selectedEdgeId) ?? result?.edges[0],
    [result, selectedEdgeId],
  )

  return (
    <main className="analysis-page relationship-page">
      <header className="analysis-heading">
        <div>
          <span className="eyebrow muted">STORED SERIES · LAGGED CORRELATION</span>
          <h1>Economic Relationship Analyzer</h1>
          <p>Compare aligned historical observations. Drag nodes to explore the evidence map.</p>
        </div>
        <div className="relationship-method">{result?.minimum_overlap ?? 8}+ overlapping periods · up to {result?.max_lag ?? 5} periods lag</div>
      </header>

      {error && (
        <section className="analysis-notice error" role="alert">
          <AlertCircle size={17} /><span>{error}</span>
          <button className="glass-button" onClick={() => { setLoading(true); setReload((value) => value + 1) }}>
            <RefreshCw size={14} /> Retry
          </button>
        </section>
      )}
      {loading && <section className="analysis-state glass" aria-live="polite">Calculating alignments from stored observations...</section>}
      {!loading && !error && result && result.nodes.length === 0 && (
        <section className="analysis-state glass">No annual or monthly stored observations are available for comparison.</section>
      )}

      {!loading && !error && result && result.nodes.length > 0 && (
        <>
          <section className="relationship-layout">
            <div className="panel glass relationship-graph-panel">
              <div className="analysis-panel-heading">
                <div><span className="eyebrow muted">OBSERVED ASSOCIATIONS</span><h2>{result.edges.length} relationship{result.edges.length === 1 ? '' : 's'} meet the data threshold</h2></div>
                <span className="relationship-key"><i className="positive" />Positive <i className="negative" />Negative</span>
              </div>
              {result.edges.length === 0 && <p className="relationship-empty-note">No series pair meets the overlap and variability requirements at the selected lags.</p>}
              <div className="relationship-flow">
                <ReactFlow
                  nodes={nodes}
                  edges={edges}
                  nodeTypes={NODE_TYPES}
                  edgeTypes={EDGE_TYPES}
                  onNodesChange={onNodesChange}
                  onEdgesChange={onEdgesChange}
                  onEdgeClick={(_, edge) => setSelectedEdgeId(edge.data?.relationshipId ?? '')}
                  fitView
                  fitViewOptions={{ padding: 0.18 }}
                  minZoom={0.35}
                  maxZoom={1.5}
                >
                  <Background color="rgba(148,163,184,.16)" gap={24} size={1} />
                  <Controls />
                </ReactFlow>
              </div>
              <p className="analysis-disclaimer">{result.disclaimer}</p>
            </div>

            <aside className="panel glass relationship-detail">
              <span className="eyebrow muted">RELATIONSHIP EVIDENCE</span>
              {selectedEdge ? (
                <>
                  <h2>{selectedEdge.explanation}</h2>
                  <div className="relationship-facts">
                    <div><span>Pearson correlation</span><b className={selectedEdge.correlation >= 0 ? 'positive-text' : 'negative-text'}>{selectedEdge.correlation.toFixed(3)}</b></div>
                    <div><span>Overlapping pairs</span><b>{selectedEdge.overlap_count}</b></div>
                    <div><span>Series A periods</span><b>{selectedEdge.series_a_period_start} — {selectedEdge.series_a_period_end}</b></div>
                    <div><span>Series B periods</span><b>{selectedEdge.series_b_period_start} — {selectedEdge.series_b_period_end}</b></div>
                  </div>
                  <div className="relationship-sources">
                    <a href={selectedEdge.series_a_source_url} target="_blank" rel="noreferrer">{selectedEdge.series_a_source} source</a>
                    <a href={selectedEdge.series_b_source_url} target="_blank" rel="noreferrer">{selectedEdge.series_b_source} source</a>
                  </div>
                  <div className="lag-chart-heading">Correlation by lag</div>
                  <div className="relationship-lag-chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={selectedEdge.lag_results} margin={{ top: 8, right: 6, left: -18, bottom: 2 }}>
                        <CartesianGrid stroke="rgba(148,163,184,.08)" vertical={false} />
                        <XAxis dataKey="lag" tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} />
                        <YAxis domain={[-1, 1]} ticks={[-1, 0, 1]} tick={{ fill: '#7F899F', fontSize: 9 }} tickLine={false} axisLine={false} />
                        <ReferenceLine y={0} stroke="rgba(148,163,184,.32)" />
                        <Tooltip
                          contentStyle={{ background: '#11162B', border: '1px solid rgba(148,163,184,.2)', borderRadius: 9, color: '#F4F7FF' }}
                          formatter={(value) => [Number(value).toFixed(3), 'Correlation']}
                          labelFormatter={(lag) => `${lag} ${selectedEdge.lag_unit} lag`}
                        />
                        <Bar dataKey="correlation" radius={[4, 4, 0, 0]}>
                          {selectedEdge.lag_results.map((row) => <Cell key={row.lag} fill={row.correlation >= 0 ? '#34D399' : '#FB7185'} />)}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </>
              ) : <p className="relationship-empty-note">No eligible pair to inspect.</p>}
            </aside>
          </section>

          {result.excluded_series.length > 0 && (
            <details className="panel glass relationship-excluded">
              <summary>{result.excluded_series.length} series excluded from regular-lag analysis</summary>
              <div>{result.excluded_series.map((item) => <p key={item.id}><b>{item.label}</b> · {item.reason}</p>)}</div>
            </details>
          )}
          <p className="analysis-method-note">Method: {result.method} Pairs without enough overlap or non-zero variance are omitted. Lag association is descriptive, not causal or predictive.</p>
        </>
      )}
    </main>
  )
}
