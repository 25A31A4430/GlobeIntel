import { useEffect, useRef, useState } from 'react'
import { BrowserRouter, Link, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Bell, Bot, ChevronDown,
  CircleDollarSign, Globe2, LayoutDashboard, Menu, PieChart, Search, Settings,
  SlidersHorizontal, Sparkles, TrendingUp, Upload, WalletCards, X, Plus,
  ShieldCheck, Clock3, Landmark, BriefcaseBusiness, Target,
  Database, LogOut, Download, Send, Trash2
} from 'lucide-react'
import {
  Area, AreaChart, CartesianGrid, Cell, Line,
  Pie, PieChart as RePieChart, ResponsiveContainer, Tooltip, XAxis, YAxis
} from 'recharts'
import { demoExpenseCategories, formatDemoReading, formatDemoValue, getDemoIndicator } from './data/demoData'
import { useDemoDataStore } from './state/demoDataStore'
import { apiRequest, clearSession, getAccessToken, getSessionUser, setSession, type AuthUser, type Budget, type Expense } from './services/api'
import { TrendDetection } from './pages/TrendDetection'
import { RelationshipAnalyzer } from './pages/RelationshipAnalyzer'
import { GlobalImpactAnalyzer } from './pages/GlobalImpactAnalyzer'
import { SectorAnalysis } from './pages/SectorAnalysis'

const INITIAL_DATE = new Date()
const INITIAL_MONTH = INITIAL_DATE.toISOString().slice(0, 7)
const INITIAL_DAY = INITIAL_DATE.toISOString().slice(0, 10)

const tickerIndicators = [
  ['INDIA CPI', 'india-cpi'],
  ['GDP GROWTH', 'india-gdp'],
  ['RBI RATE', 'rbi-repo'],
  ['BRENT OIL', 'brent-oil'],
  ['US FED RATE', 'us-fed-rate'],
]

const navItems = [
  { label: 'Overview', icon: LayoutDashboard, path: '/dashboard' },
  { label: 'AI Assistant', icon: Bot, path: '/assistant' },
  { label: 'Expenses', icon: WalletCards, path: '/expenses' },
  { label: 'Time Machine', icon: Clock3, path: '/time-machine' },
  { label: 'Trend Detection', icon: TrendingUp, path: '/trends' },
  { label: 'Relationship Map', icon: Activity, path: '/relationships' },
  { label: 'Global Impact', icon: Globe2, path: '/global-impact' },
  { label: 'Sector Analysis', icon: BriefcaseBusiness, path: '/sectors' },
  { label: 'FinTech Hub', icon: Landmark, path: '/fintech' },
]

function Brand() {
  return (
    <Link className="brand" to="/">
      <span className="brand-mark"><Globe2 size={19} /></span>
      <span>Globe<span>Intel</span></span>
    </Link>
  )
}

function LiquidButton({ children, to, secondary = false, onClick }: {
  children: React.ReactNode; to?: string; secondary?: boolean; onClick?: () => void
}) {
  const content = <>{children}<ArrowRight size={16} /></>
  if (to) return <Link className={`liquid-button ${secondary ? 'secondary' : ''}`} to={to}>{content}</Link>
  return <button className={`liquid-button ${secondary ? 'secondary' : ''}`} onClick={onClick}>{content}</button>
}

function TopTicker() {
  const data = useDemoDataStore((state) => state.data)
  const mode = useDemoDataStore((state) => state.mode)
  return (
    <div className="ticker">
      <div className={`ticker-live ${mode === 'DEMO' ? 'demo' : mode === 'NONE' ? 'offline' : 'source'}`}><span /> {mode === 'DEMO' ? 'DEMO' : mode === 'LIVE' ? 'SOURCE DATA' : 'NO DATA'}</div>
      <div className="ticker-track">
        {tickerIndicators.map(([name, id]) => (
          <div className="ticker-item" key={name}>
            <b>{name}</b><span>{data ? formatDemoReading(getDemoIndicator(id, data)) : '—'}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

function Landing() {
  const navigate = useNavigate()
  return (
    <main className="landing">
      <nav className="landing-nav">
        <Brand />
        <div className="nav-links">
          <a href="#features">Intelligence</a>
          <a href="#features">Markets</a>
          <a href="#features">Personal Finance</a>
        </div>
        <div className="nav-actions">
          <Link className="text-button" to="/login">Sign in</Link>
          <LiquidButton to="/onboarding">Try demo</LiquidButton>
        </div>
      </nav>
      <TopTicker />
      <section className="hero-section">
        <motion.div className="hero-copy" initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }}>
          <div className="eyebrow"><Sparkles size={14} /> AI ECONOMIC INTELLIGENCE</div>
          <h1>Understand the economy.<br /><span>Make smarter decisions.</span></h1>
          <p>One intelligent view of global markets, Indian economic shifts and your personal finances.</p>
          <div className="hero-actions">
            <LiquidButton to="/onboarding">Start your demo</LiquidButton>
            <LiquidButton to="/dashboard" secondary>Explore dashboard</LiquidButton>
          </div>
          <div className="hero-trust">
            <span><ShieldCheck size={15} /> Private & secure</span>
            <span><Database size={15} /> Clearly labelled sample data</span>
          </div>
        </motion.div>
        <motion.div className="hero-visual" initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.15 }}>
          <div className="orbit orbit-one" /><div className="orbit orbit-two" />
          <div className="dashboard-stage">
            <div className="stage-card stage-left">
              <span>Personal inflation · sample</span><strong>5.8%</strong>
              <div className="mini-bars"><i /><i /><i /><i /><i /></div>
            </div>
            <div className="stage-card stage-main">
              <div className="stage-head"><span>India Growth Outlook · sample</span><em>DEMO</em></div>
              <div className="stage-chart">
                {[45, 58, 51, 68, 63, 82, 76, 91].map((h, i) => <i key={i} style={{ height: `${h}%` }} />)}
              </div>
            </div>
            <div className="stage-card stage-right">
              <span>Illustrative scenario</span><strong>Oil price sensitivity</strong>
              <p>Example only; not a current market signal.</p>
            </div>
            <div className="stage-platform" />
          </div>
        </motion.div>
      </section>
      <section className="feature-strip" id="features">
        {[
          [Globe2, 'Global → India', 'Trace oil, Fed and trade shocks'],
          [Bot, 'AI explanations', 'Clear answers with sources'],
          [PieChart, 'Personal economy', 'Inflation and spending, personalised'],
        ].map(([Icon, title, text]) => (
          <button key={title as string} onClick={() => navigate('/dashboard')} className="feature-card">
            <Icon size={22} /><div><b>{title as string}</b><span>{text as string}</span></div><ArrowRight size={15} />
          </button>
        ))}
      </section>
    </main>
  )
}

function AuthPage({ onboarding = false }: { onboarding?: boolean }) {
  const [step, setStep] = useState(1)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [city, setCity] = useState('Mumbai')
  const [monthlyIncome, setMonthlyIncome] = useState('85000')
  const [budgets, setBudgets] = useState<Record<string, string>>({ Housing: '25000', Food: '12000', Transport: '8000', Lifestyle: '10000' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    if (onboarding && step < 3) {
      setStep(step + 1)
      return
    }

    setBusy(true)
    try {
      if (onboarding) {
        const session = await apiRequest<{ access_token: string; user: AuthUser }>('/auth/register', {
          method: 'POST',
          body: JSON.stringify({ email, password, name }),
        })
        setSession(session.access_token, session.user)
        const profile = await apiRequest<{ city: string; monthly_income: string }>('/profile', {
          method: 'PUT',
          body: JSON.stringify({ city, monthly_income: monthlyIncome }),
        })
        await Promise.all(Object.entries(budgets).map(([category, monthly_limit]) =>
          apiRequest<Budget>('/budgets', { method: 'PUT', body: JSON.stringify({ category, monthly_limit }) }),
        ))
        setSession(session.access_token, { ...session.user, city: profile.city, monthly_income: profile.monthly_income })
      } else {
        const session = await apiRequest<{ access_token: string; user: AuthUser }>('/auth/login', {
          method: 'POST',
          body: JSON.stringify({ email, password }),
        })
        setSession(session.access_token, session.user)
      }
      navigate('/dashboard')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to complete sign-in.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <main className="auth-page">
      <Brand />
      <motion.form className="auth-card" onSubmit={submit} initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}>
        {onboarding && <div className="steps"><span className={step >= 1 ? 'active' : ''}>1 Profile</span><i /><span className={step >= 2 ? 'active' : ''}>2 Income</span><i /><span className={step >= 3 ? 'active' : ''}>3 Budget</span></div>}
        {step === 1 && <>
          <div className="auth-icon"><Sparkles size={22} /></div>
          <h1>{onboarding ? 'Build your economic profile' : 'Welcome back'}</h1>
          <p>{onboarding ? 'Create a private account to save your profile and expenses.' : 'Sign in to continue to your intelligence hub.'}</p>
          {onboarding ? <>
            <label>Name<input required value={name} onChange={(event) => setName(event.target.value)} placeholder="Aarav Mehta" /></label>
            <label>Email address<input required type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" /></label>
            <label>Password<input required type="password" minLength={10} autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="At least 10 characters" /></label>
            <label>City<select value={city} onChange={(event) => setCity(event.target.value)}><option>Mumbai</option><option>Bengaluru</option><option>Delhi</option><option>Chennai</option><option>Pune</option></select></label>
          </> : <>
            <label>Email address<input required type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" /></label>
            <label>Password<input required type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Your password" /></label>
          </>}
        </>}
        {step === 2 && <>
          <div className="auth-icon"><CircleDollarSign size={22} /></div><h1>Monthly income</h1><p>This helps us estimate disposable income and goals.</p>
          <label>Net monthly income (₹)<input required type="number" min="1" step="0.01" value={monthlyIncome} onChange={(event) => setMonthlyIncome(event.target.value)} /></label>
          <label>Employment type<select defaultValue="Salaried"><option>Salaried</option><option>Self-employed</option><option>Student</option><option>Freelance</option></select></label>
        </>}
        {step === 3 && <>
          <div className="auth-icon"><Target size={22} /></div><h1>Set your spending</h1><p>Use rough monthly estimates. You can refine them later.</p>
          <div className="budget-grid">{Object.entries(budgets).map(([category, amount]) => <label key={category}>{category}<input type="number" min="0.01" step="0.01" required value={amount} onChange={(event) => setBudgets((current) => ({ ...current, [category]: event.target.value }))} /></label>)}</div>
        </>}
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="liquid-button" type="submit" disabled={busy}>{busy ? 'Please wait…' : onboarding ? (step === 3 ? 'Create dashboard' : 'Continue') : 'Sign in'}<ArrowRight size={16} /></button>
      </motion.form>
    </main>
  )
}

function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false)
  const sessionUser = getSessionUser()
  const initials = sessionUser?.name.split(/\s+/).map((part) => part[0]).join('').slice(0, 2).toUpperCase() || 'GI'
  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
        <div className="sidebar-head"><Brand /><button className="icon-button close-nav" onClick={() => setMobileOpen(false)}><X size={18} /></button></div>
        <div className="workspace"><span className="avatar">{initials}</span><div><b>{sessionUser?.name ?? 'Guest workspace'}</b><small>{sessionUser ? 'Personal account' : 'Demo access'}</small></div><ChevronDown size={14} /></div>
        <nav>{navItems.map((item) => <NavLink key={item.path} to={item.path} onClick={() => setMobileOpen(false)}><item.icon size={18} /><span>{item.label}</span></NavLink>)}</nav>
        <div className="sidebar-bottom">
          <NavLink to="/settings"><Settings size={18} /><span>Settings</span></NavLink>
          <Link to="/" onClick={clearSession}><LogOut size={18} /><span>Sign out</span></Link>
        </div>
      </aside>
      {mobileOpen && <button className="nav-overlay" aria-label="Close menu" onClick={() => setMobileOpen(false)} />}
      <div className="app-main">
        <header className="app-header">
          <button className="icon-button menu-button" onClick={() => setMobileOpen(true)}><Menu size={20} /></button>
          <div className="search"><Search size={17} /><input placeholder="Search indicators, markets or topics" /><kbd>⌘ K</kbd></div>
          <div className="header-actions"><ProviderDataButton /><DemoDataButton /><button className="icon-button" aria-label="Filters"><SlidersHorizontal size={18} /></button><button className="icon-button notification" aria-label="Notifications"><Bell size={18} /><i /></button><span className="avatar">{initials}</span></div>
        </header>
        <TopTicker />
        <div className="page-scroll">{children}</div>
      </div>
    </div>
  )
}

function DemoDataButton() {
  const loading = useDemoDataStore((state) => state.loading)
  const loadDemoData = useDemoDataStore((state) => state.loadDemoData)
  return (
    <button className="glass-button demo-data-button" onClick={() => void loadDemoData()} disabled={loading}>
      <Database size={15} />{loading ? 'Loading…' : 'Demo Data'}
    </button>
  )
}

function ProviderDataButton() {
  const loading = useDemoDataStore((state) => state.loading)
  const loadLiveData = useDemoDataStore((state) => state.loadLiveData)
  return (
    <button className="glass-button demo-data-button provider-data-button" onClick={() => void loadLiveData()} disabled={loading}>
      <Activity size={15} />{loading ? 'Loading…' : 'Provider Data'}
    </button>
  )
}

function DemoDataFeedback() {
  const feedback = useDemoDataStore((state) => state.feedback)
  const clearFeedback = useDemoDataStore((state) => state.clearFeedback)

  useEffect(() => {
    if (!feedback) return
    const timer = window.setTimeout(clearFeedback, 6000)
    return () => window.clearTimeout(timer)
  }, [feedback, clearFeedback])

  if (!feedback) return null
  return <div className={`data-toast ${feedback.kind}`} role={feedback.kind === 'error' ? 'alert' : 'status'}>{feedback.message}</div>
}

function MetricCard({ label, value, change, icon: Icon, tone }: {
  label: string; value: string; change: string; icon: React.ElementType; tone: 'violet' | 'cyan' | 'green' | 'amber'
}) {
  return <motion.article className="metric-card glass" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
    <div className={`metric-icon ${tone}`}><Icon size={18} /></div>
    <div className="metric-content"><span>{label}</span><strong>{value}</strong></div>
    <div className={`metric-change ${change.startsWith('+') ? 'gain' : change.startsWith('-') ? 'loss' : 'neutral'}`}>{change.startsWith('+') ? <ArrowUpRight size={13} /> : change.startsWith('-') ? <ArrowDownRight size={13} /> : null}{change}</div>
  </motion.article>
}

function Dashboard() {
  const data = useDemoDataStore((state) => state.data)
  const [budgetAlerts, setBudgetAlerts] = useState<Array<{ category: string; spent: number; monthly_limit: number; ratio: number; severity: 'warning' | 'overrun' }>>([])
  const [budgetAlertError, setBudgetAlertError] = useState('')
  useEffect(() => {
    if (!getAccessToken()) return
    let active = true
    void apiRequest<{ alerts: typeof budgetAlerts }>('/alerts').then((result) => {
      if (active) setBudgetAlerts(result.alerts)
    }).catch((requestError: unknown) => {
      if (active) setBudgetAlertError(requestError instanceof Error ? requestError.message : 'Unable to load budget alerts.')
    })
    return () => { active = false }
  }, [])
  const indiaChart = data ? getDemoIndicator(data.mode === 'LIVE' ? 'india-cpi-annual' : 'india-cpi', data) : undefined
  const globalChart = data ? getDemoIndicator('global-cpi', data) : undefined
  const chartPeriods = [...new Set([...(indiaChart?.periods ?? data?.periods ?? []), ...(globalChart?.periods ?? [])])].sort()
  const chartData = chartPeriods.map((period, index) => {
    const indiaIndex = indiaChart?.periods?.indexOf(period) ?? index
    const globalIndex = globalChart?.periods?.indexOf(period) ?? index
    return {
      name: period,
      india: indiaChart?.series?.[indiaIndex] ?? null,
      world: globalChart?.series?.[globalIndex] ?? null,
    }
  })
  const indicator = (id: string) => data ? getDemoIndicator(id, data) : undefined
  const inflation = indicator('india-cpi')
  const metrics = [
    { label: 'Retail Inflation · India', indicator: inflation, value: data ? formatDemoValue(inflation) : '—', icon: Activity, tone: 'violet' as const },
    { label: 'GDP Growth · India', indicator: indicator('india-gdp'), value: data ? formatDemoValue(indicator('india-gdp')) : '—', icon: Globe2, tone: 'cyan' as const },
    { label: 'RBI Policy Rate', indicator: indicator('rbi-repo'), value: data ? formatDemoValue(indicator('rbi-repo')) : '—', icon: Landmark, tone: 'green' as const },
    { label: 'Sensex Index', indicator: indicator('sensex'), value: data ? formatDemoValue(indicator('sensex')) : '—', icon: TrendingUp, tone: 'amber' as const },
  ]
  return <AppShell><main className="dashboard">
    <div className="page-heading"><div><span className="eyebrow muted">PERSONAL ECONOMIC OVERVIEW</span><h1>Good morning, {getSessionUser()?.name.split(' ')[0] ?? 'there'}</h1></div><Link className="glass-button" to="/expenses"><Plus size={16} /> Add transaction</Link></div>
    {data ? <div className={`demo-notice ${data.mode === 'LIVE' ? 'provider-notice' : ''}`}><Database size={15}/><span><b>{data.mode === 'LIVE' ? 'PROVIDER DATA · PER-SERIES STATUS' : 'ILLUSTRATIVE DEMO DATA'}</b> · {data.disclaimer}</span></div> : <div className="demo-notice unloaded"><Database size={15}/><span>No provider data loaded. Use <b>Provider Data</b> to request stored API observations or <b>Demo Data</b> to load illustrative samples.</span></div>}
    <div className="metrics-grid">
      {metrics.map(({ indicator: item, ...metric }) => <MetricCard key={metric.label} {...metric} change={data ? data.mode === 'DEMO' ? 'DEMO' : item?.status ?? 'No data' : 'No data'} />)}
    </div>
    <div className="dashboard-grid">
      <section className="panel glass economy-panel">
        <div className="panel-head"><div><span>{data ? data.mode === 'LIVE' ? 'ANNUAL PROVIDER OBSERVATIONS · % Y/Y' : 'ILLUSTRATIVE SAMPLE · NOT A HISTORICAL SERIES' : 'NO DATA LOADED'}</span><h2>India CPI vs global CPI · % y/y</h2></div></div>
        <div className="chart-wrap">
          {data ? <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <defs><linearGradient id="india" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.38}/><stop offset="95%" stopColor="#8B5CF6" stopOpacity={0}/></linearGradient></defs>
              <CartesianGrid stroke="rgba(148,163,184,.08)" vertical={false}/>
              <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{fill:'#7C879F',fontSize:11}}/>
              <YAxis axisLine={false} tickLine={false} tick={{fill:'#7C879F',fontSize:11}}/>
              <Tooltip contentStyle={{background:'#11162B',border:'1px solid rgba(139,92,246,.3)',borderRadius:12}}/>
              <Area type="monotone" dataKey="india" name={`India CPI · ${indiaChart?.source ?? ''}`} stroke="#8B5CF6" strokeWidth={2.5} fill="url(#india)" connectNulls={false}/>
              <Line type="monotone" dataKey="world" name={`Global CPI · ${globalChart?.source ?? ''}`} stroke="#22D3EE" strokeWidth={2} dot={false} connectNulls={false}/>
            </AreaChart>
          </ResponsiveContainer> : <div className="chart-empty">Load provider data or demo data to view indicators.</div>}
        </div>
      </section>
      <section className="panel glass alert-panel">
        <div className="panel-head"><div><span>PERSONAL BUDGET ALERTS</span><h2>{budgetAlerts.length ? 'Budget thresholds reached' : 'Budget monitor'}</h2></div><Bell size={16} color="#A78BFA" /></div>
        {budgetAlertError ? <div className="chart-empty" role="alert">{budgetAlertError}</div> :
          budgetAlerts.length ? budgetAlerts.map((alert) => <div className="alert-item dataset-item" key={alert.category}><div className={`alert-icon ${alert.severity === 'overrun' ? 'amber' : 'violet'}`}><CircleDollarSign size={17} /></div><div><b>{alert.category} budget</b><p>{Math.round(alert.ratio * 100)}% of monthly limit</p></div><strong>₹{Number(alert.spent).toLocaleString('en-IN')} / ₹{Number(alert.monthly_limit).toLocaleString('en-IN')}</strong></div>) :
          <div className="chart-empty">{getAccessToken() ? 'No category budget has reached 80% of its monthly limit.' : 'Sign in and set category budgets to receive personal spending alerts.'}</div>}
      </section>
      <section className="panel glass spending-panel">
        <div className="panel-head"><div><span>ILLUSTRATIVE PROFILE · NOT USER TRANSACTIONS</span><h2>Sample expense mix</h2></div><button className="icon-button"><Download size={16} /></button></div>
        <div className="spending-content">
          {data ? <><div className="donut"><ResponsiveContainer width="100%" height="100%"><RePieChart><Pie data={demoExpenseCategories} dataKey="value" innerRadius={48} outerRadius={68} paddingAngle={3}>{demoExpenseCategories.map((entry) => <Cell key={entry.name} fill={entry.color}/>)}</Pie></RePieChart></ResponsiveContainer><div><strong>Sample mix</strong><span>Illustrative</span></div></div>
          <div className="spending-list">{demoExpenseCategories.map((item) => <div key={item.name}><i style={{background:item.color}}/><span>{item.name}</span><b>{item.value}%</b></div>)}</div></> : <div className="chart-empty">Sample profile mix is available after loading demo data.</div>}
        </div>
      </section>
      <section className="panel glass sectors-panel">
        <div className="panel-head"><div><span>GLOBAL CONTEXT</span><h2>Selected global indicators</h2></div></div>
        {data ? <div className="sector-list">{data.indicators.filter((item) => item.geography !== 'India').map((item) => <div className="global-indicator" key={item.id}><span>{item.label}</span><b>{formatDemoReading(item)}{data.mode === 'LIVE' && <small> · {item.status ?? 'UNAVAILABLE'}</small>}</b></div>)}</div> : <div className="chart-empty">No global indicator values loaded.</div>}
      </section>
    </div>
  </main></AppShell>
}

function Assistant() {
  const [messages, setMessages] = useState<Array<{
    role: 'assistant' | 'user'
    text: string
    sources?: Array<{ label: string; value: number; unit: string; period: string; source: string; source_url: string }>
  }>>([{ role: 'assistant', text: 'Ask about the economy. I use stored provider observations only, include source periods, and will say when evidence is missing.' }])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const send = async () => {
    const question = input.trim()
    if (!question || sending) return
    setMessages((current) => [...current, { role: 'user', text: question }])
    setInput('')
    setError('')
    if (!getAccessToken()) {
      setMessages((current) => [...current, { role: 'assistant', text: 'Sign in to ask questions. Your answer will use stored provider observations and cite their source and period.' }])
      return
    }

    setSending(true)
    try {
      const result = await apiRequest<{
        answer: string
        disclaimer: string
        sources: Array<{ label: string; value: number; unit: string; period: string; source: string; source_url: string }>
      }>('/assistant/ask', { method: 'POST', body: JSON.stringify({ question }) })
      setMessages((current) => [...current, { role: 'assistant', text: `${result.answer} ${result.disclaimer}`, sources: result.sources }])
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to reach the assistant.')
      setMessages((current) => [...current, { role: 'assistant', text: 'I could not retrieve a sourced answer. Please try again later.' }])
    } finally {
      setSending(false)
    }
  }
  const user = getSessionUser()
  return <AppShell><main className="assistant-page">
    <div className="assistant-heading"><div><span className="eyebrow muted">PERSONAL ECONOMIC ASSISTANT</span><h1>Ask GlobeIntel</h1></div><span className="model-status"><i /> Stored provider observations only</span></div>
    <div className="chat-layout">
      <section className="chat-panel glass">
        <div className="chat-messages">{messages.map((m,i) => <motion.div initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} key={i} className={`message ${m.role}`}>
          {m.role === 'assistant' && <div className="assistant-avatar"><Sparkles size={16}/></div>}
          <div className="message-body"><p>{m.text}</p>{m.sources && m.sources.length > 0 && <div className="answer-meta">
            <div className="sources"><Database size={14}/> Stored provider observations<span>Source and period shown</span></div>
            <div className="source-links">{m.sources.map((source) => <a key={`${source.label}-${source.period}`} href={source.source_url} target="_blank" rel="noreferrer">{source.label}: {source.value} {source.unit} · {source.period} · {source.source}</a>)}</div>
          </div>}</div>
        </motion.div>)}</div>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="chat-input"><input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && void send()} placeholder="Ask about inflation, markets or your finances..." aria-label="Ask GlobeIntel" /><button onClick={() => void send()} disabled={sending} aria-label="Send question"><Send size={17}/></button></div>
        <div className="suggestions"><button onClick={() => setInput('Why are vegetable prices increasing?')}>Why are vegetable prices rising?</button><button onClick={() => setInput('How could a fuel hike affect my budget?')}>Fuel hike impact</button><button onClick={() => setInput('Explain today’s market moves')}>Today’s market</button></div>
      </section>
      <aside className="context-panel">
        <section className="panel glass"><div className="panel-head"><div><span>Your context</span><h2>Profile signals</h2></div></div><div className="context-row"><span>City</span><b>{user?.city ?? 'Not set'}</b></div><div className="context-row"><span>Monthly income</span><b>{user?.monthly_income ? `₹${Number(user.monthly_income).toLocaleString('en-IN')}` : 'Not set'}</b></div><div className="context-row"><span>Personal data</span><b>{user ? 'Private' : 'Sign in required'}</b></div></section>
        <section className="panel glass"><div className="panel-head"><div><span>DATA STATUS</span><h2>Provider observations</h2></div></div><p className="context-note">The assistant does not infer a cause from correlation and does not use bundled demo values for answers.</p></section>
      </aside>
    </div>
  </main></AppShell>
}

function Expenses() {
  const [tab, setTab] = useState('Transactions')
  const [transactions, setTransactions] = useState<Expense[]>([])
  const [budgets, setBudgets] = useState<Budget[]>([])
  const [month, setMonth] = useState(INITIAL_MONTH)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(Boolean(getAccessToken()))
  const [error, setError] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [spentOn, setSpentOn] = useState(INITIAL_DAY)
  const [merchant, setMerchant] = useState('')
  const [category, setCategory] = useState('Food')
  const [amount, setAmount] = useState('')
  const [categoryConfidence, setCategoryConfidence] = useState<number | null>(null)
  const [categorizing, setCategorizing] = useState(false)
  const [budgetCategory, setBudgetCategory] = useState('Food')
  const [budgetLimit, setBudgetLimit] = useState('')
  const [anomalyResult, setAnomalyResult] = useState<{
    available: boolean
    message?: string
    method?: string
    evaluation?: { labelled_metrics: null; note: string }
    anomalies: Array<{ id: number; score: number; merchant: string; amount: string; spent_on: string }>
  } | null>(null)
  const [modelMetrics, setModelMetrics] = useState<{
    expense_categorization: { accuracy: number; weighted_f1: number; evaluation_data: string; cross_validation: string }
    expense_anomaly_detection: { model: string; evaluation: string }
  } | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  useEffect(() => {
    let active = true
    if (!getAccessToken()) return
    const request = tab === 'Budgets'
      ? apiRequest<Budget[]>('/budgets')
      : apiRequest<Expense[]>(`/expenses?month=${encodeURIComponent(month)}`)
    void request.then((result) => {
      if (!active) return
      if (tab === 'Budgets') setBudgets(result as Budget[])
      else setTransactions(result as Expense[])
    }).catch((requestError: unknown) => {
      if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load personal finance data.')
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [tab, month])

  useEffect(() => {
    if (tab !== 'Insights' || !getAccessToken()) return
    let active = true
    void Promise.all([
      apiRequest<typeof anomalyResult>('/expenses/anomalies'),
      apiRequest<typeof modelMetrics>('/ml/metrics'),
    ]).then(([anomalies, metrics]) => {
      if (active) {
        setAnomalyResult(anomalies)
        setModelMetrics(metrics)
      }
    }).catch((requestError: unknown) => {
      if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load model insights.')
    })
    return () => { active = false }
  }, [tab])

  const visibleTransactions = transactions.filter((item) =>
    `${item.merchant} ${item.category}`.toLowerCase().includes(search.toLowerCase()),
  )

  const saveExpense = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const saved = await apiRequest<Expense>('/expenses', {
        method: 'POST',
        body: JSON.stringify({ spent_on: spentOn, merchant, category, amount }),
      })
      if (saved.spent_on.slice(0, 7) === month) setTransactions((current) => [saved, ...current])
      setMerchant('')
      setAmount('')
      setFormOpen(false)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to save expense.')
    } finally {
      setLoading(false)
    }
  }

  const suggestCategory = async () => {
    if (!merchant.trim()) {
      setError('Enter a merchant name before requesting a category suggestion.')
      return
    }
    setCategorizing(true)
    setError('')
    try {
      const suggestion = await apiRequest<{ category: string; score: number }>('/expenses/categorize', {
        method: 'POST',
        body: JSON.stringify({ merchant }),
      })
      setCategory(suggestion.category)
      setCategoryConfidence(suggestion.score)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to suggest an expense category.')
    } finally {
      setCategorizing(false)
    }
  }

  const importCsv = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return
    setLoading(true)
    setError('')
    try {
      const result = await apiRequest<Expense[]>('/expenses/import', {
        method: 'POST',
        body: JSON.stringify({ csv_text: await file.text() }),
      })
      setTransactions((current) => [...result.filter((item) => item.spent_on.slice(0, 7) === month), ...current])
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to import CSV.')
    } finally {
      event.target.value = ''
      setLoading(false)
    }
  }

  const removeExpense = async (id: number) => {
    setError('')
    try {
      await apiRequest<void>(`/expenses/${id}`, { method: 'DELETE' })
      setTransactions((current) => current.filter((item) => item.id !== id))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to delete expense.')
    }
  }

  const saveBudget = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    try {
      const saved = await apiRequest<Budget>('/budgets', {
        method: 'PUT',
        body: JSON.stringify({ category: budgetCategory, monthly_limit: budgetLimit }),
      })
      setBudgets((current) => [...current.filter((item) => item.category !== saved.category), saved].sort((a, b) => a.category.localeCompare(b.category)))
      setBudgetLimit('')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to save budget.')
    }
  }

  const exportCsv = () => {
    const rows = [['date', 'merchant', 'category', 'amount', 'note'], ...visibleTransactions.map((item) => [item.spent_on, item.merchant, item.category, item.amount, item.note ?? ''])]
    const content = rows.map((row) => row.map((field) => `"${field.replaceAll('"', '""')}"`).join(',')).join('\r\n')
    const url = URL.createObjectURL(new Blob([content], { type: 'text/csv;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `globeintel-expenses-${month}.csv`
    link.click()
    URL.revokeObjectURL(url)
  }

  const authenticated = Boolean(getAccessToken())
  return <AppShell><main className="expenses-page">
    <div className="page-heading"><div><span className="eyebrow muted">PERSONAL FINANCE</span><h1>Expenses</h1></div><div className="heading-actions"><input ref={fileInput} type="file" accept=".csv,text/csv" onChange={(event) => void importCsv(event)} hidden /><button className="glass-button" onClick={() => fileInput.current?.click()} disabled={!authenticated || loading}><Upload size={16}/> Upload CSV</button><button className="glass-button" onClick={exportCsv} disabled={!authenticated || transactions.length === 0}><Download size={16}/> Export CSV</button><button className="glass-button primary" onClick={() => setFormOpen((open) => !open)} disabled={!authenticated}><Plus size={16}/> Add expense</button></div></div>
    {error && <div className="form-error" role="alert">{error}</div>}
    {formOpen && authenticated && <form className="expense-form panel glass" onSubmit={(event) => void saveExpense(event)}>
      <label>Date<input required type="date" value={spentOn} onChange={(event) => setSpentOn(event.target.value)} /></label>
      <label>Merchant<input required maxLength={160} value={merchant} onChange={(event) => setMerchant(event.target.value)} placeholder="e.g. Local market" /></label>
      <label>Category<select value={category} onChange={(event) => { setCategory(event.target.value); setCategoryConfidence(null) }}>{['Food','Housing','Transport','Utilities','Healthcare','Lifestyle','Other'].map((value) => <option key={value}>{value}</option>)}</select><button className="text-small category-suggest" type="button" onClick={() => void suggestCategory()} disabled={categorizing}>{categorizing ? 'Suggesting…' : categoryConfidence === null ? 'Suggest with ML' : `Model score: ${Math.round(categoryConfidence * 100)}% · confirm`}</button></label>
      <label>Amount (₹)<input required type="number" min="0.01" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} /></label>
      <button className="glass-button primary" type="submit" disabled={loading}>{loading ? 'Saving…' : 'Save expense'}</button>
    </form>}
    <div className="expense-tabs">{['Transactions','Budgets','Insights'].map((t)=><button key={t} className={tab===t?'active':''} onClick={()=>{setError('');setLoading(Boolean(getAccessToken()));setTab(t)}}>{t}</button>)}</div>
    {!authenticated ? <section className="panel glass expense-empty"><h2>Sign in to manage your expenses</h2><p>Your transactions and budgets are private to your account.</p><Link className="glass-button primary" to="/login">Sign in</Link></section> :
      loading ? <section className="panel glass expense-empty" role="status">Loading your finance data…</section> :
      tab === 'Transactions' ? <section className="panel glass transaction-panel"><div className="transaction-tools"><div className="search inline"><Search size={16}/><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search transactions" aria-label="Search transactions" /></div><label className="month-filter">Month<input type="month" value={month} onChange={(event) => {setLoading(Boolean(getAccessToken()));setMonth(event.target.value)}} /></label><span className="demo-transaction-note">Private account data</span></div><div className="table"><div className="table-row table-head"><span>Date</span><span>Merchant</span><span>Category</span><span>Amount</span><span>Source</span><span /></div>{visibleTransactions.map((item)=><div className="table-row" key={item.id}><span>{new Date(`${item.spent_on}T00:00:00`).toLocaleDateString('en-IN')}</span><span>{item.merchant}</span><span>{item.category}</span><span className="amount">₹{Number(item.amount).toLocaleString('en-IN')}</span><span className="source"><em>{item.source}</em></span><button className="icon-button row-delete" aria-label={`Delete ${item.merchant}`} onClick={() => void removeExpense(item.id)}><Trash2 size={15}/></button></div>)}{visibleTransactions.length === 0 && <div className="expense-empty">{search ? 'No matching expenses.' : 'No expenses recorded for this month. Add one or import a CSV.'}</div>}</div></section> :
      tab === 'Budgets' ? <section className="panel glass budget-panel"><div className="panel-head"><div><span>THIS MONTH</span><h2>Category budgets</h2></div></div><form className="budget-form" onSubmit={(event) => void saveBudget(event)}><label>Category<select value={budgetCategory} onChange={(event) => setBudgetCategory(event.target.value)}>{['Food','Housing','Transport','Utilities','Healthcare','Lifestyle','Other'].map((value) => <option key={value}>{value}</option>)}</select></label><label>Monthly limit (₹)<input required type="number" min="0.01" step="0.01" value={budgetLimit} onChange={(event) => setBudgetLimit(event.target.value)} /></label><button className="glass-button primary" type="submit">Save budget</button></form>{budgets.length === 0 ? <div className="expense-empty">No budgets set yet.</div> : <div className="budget-bars">{budgets.map((item) => { const ratio = Number(item.monthly_limit) > 0 ? Number(item.spent) / Number(item.monthly_limit) : 0; return <div className="budget-row" key={item.id}><div><b>{item.category}</b><span>₹{Number(item.spent).toLocaleString('en-IN')} / ₹{Number(item.monthly_limit).toLocaleString('en-IN')}</span></div><div className="budget-track"><i className={ratio > 1 ? 'over' : ''} style={{width:`${Math.min(ratio * 100, 100)}%`}}/></div></div>})}</div>}</section> :
      <div className="insights-grid">
        <section className="panel glass transaction-panel"><div className="panel-head"><div><span>PERSONAL SPENDING</span><h2>Expense insights · {month}</h2></div></div>{transactions.length === 0 ? <div className="expense-empty">Add or import expenses to see your spending breakdown.</div> : <div className="spending-list insight-list">{[...new Set(transactions.map((item) => item.category))].map((value) => { const total = transactions.filter((item) => item.category === value).reduce((sum, item) => sum + Number(item.amount), 0); return <div key={value}><span>{value}</span><b>₹{total.toLocaleString('en-IN')}</b></div>})}</div>}</section>
        <section className="panel glass transaction-panel"><div className="panel-head"><div><span>MODEL EVALUATION</span><h2>Expense categorization</h2></div></div>{modelMetrics ? <div className="model-metrics"><b>TF-IDF + Logistic Regression</b><span>4-fold accuracy: {(modelMetrics.expense_categorization.accuracy * 100).toFixed(1)}%</span><span>Weighted F1: {(modelMetrics.expense_categorization.weighted_f1 * 100).toFixed(1)}%</span><small>{modelMetrics.expense_categorization.evaluation_data}. Metrics are not a production accuracy guarantee.</small></div> : <div className="expense-empty">Evaluation metrics are unavailable.</div>}</section>
        <section className="panel glass transaction-panel"><div className="panel-head"><div><span>ANOMALY SIGNALS</span><h2>Unusual amounts</h2></div></div>{anomalyResult?.available ? anomalyResult.anomalies.length ? <div className="anomaly-list">{anomalyResult.anomalies.map((item) => <div key={item.id}><b>{item.merchant}</b><span>{item.spent_on} · ₹{Number(item.amount).toLocaleString('en-IN')}</span></div>)}</div> : <div className="expense-empty">No unusual amounts flagged in the current sample.</div> : <div className="expense-empty">{anomalyResult?.message ?? 'Anomaly detector is waiting for enough personal transactions.'}</div>}<small className="model-footnote">{modelMetrics?.expense_anomaly_detection.evaluation}</small></section>
      </div>}
  </main></AppShell>
}

function PlaceholderPage({title, subtitle, icon: Icon}: {title:string;subtitle:string;icon:React.ElementType}) {
  const data = useDemoDataStore((state) => state.data)
  return <AppShell><main className="placeholder-page"><div className="placeholder-orb"><Icon size={42}/></div><span className="eyebrow muted">GLOBEINTEL INTELLIGENCE</span><h1>{title}</h1><p>{subtitle}</p>
    {data ? <section className="panel glass module-data"><div className="module-data-heading"><Database size={16}/><div><b>{data.mode === 'LIVE' ? 'Provider dataset loaded' : 'Illustrative demo dataset loaded'}</b><span>{data.mode === 'LIVE' ? `${data.indicators.length} provider series · individual status and source attribution available` : `${data.indicators.length} sample indicators · not verified real-world observations`}</span></div></div><div className="module-data-grid">{data.indicators.map((item)=><div key={item.id} title={item.statusDetail}><span>{item.label}{data.mode === 'LIVE' ? ` · ${item.status ?? 'UNAVAILABLE'}${item.period ? ` · ${item.period}` : ''}` : ''}</span><b>{formatDemoReading(item)}</b></div>)}</div></section> :
      <div className="panel glass placeholder-chart"><p>No dataset loaded. The chart below is a decorative preview, not economic data.</p><div className="coming-dots">{[40,68,52,82,64,78,58,88].map((h,i)=><i key={i} style={{height:`${h}%`}}/>)} </div></div>}
    <DemoDataButton />
  </main></AppShell>
}

function AppRoutes() {
  return <Routes>
    <Route path="/" element={<Landing/>}/>
    <Route path="/login" element={<AuthPage/>}/>
    <Route path="/onboarding" element={<AuthPage onboarding/>}/>
    <Route path="/dashboard" element={<Dashboard/>}/>
    <Route path="/assistant" element={<Assistant/>}/>
    <Route path="/expenses" element={<Expenses/>}/>
    <Route path="/time-machine" element={<PlaceholderPage title="Economic Time Machine" subtitle="Travel through historical shocks and see what happened next." icon={Clock3}/>}/>
    <Route path="/trends" element={<AppShell><TrendDetection/></AppShell>}/>
    <Route path="/relationships" element={<AppShell><RelationshipAnalyzer/></AppShell>}/>
    <Route path="/global-impact" element={<AppShell><GlobalImpactAnalyzer/></AppShell>}/>
    <Route path="/sectors" element={<AppShell><SectorAnalysis/></AppShell>}/>
    <Route path="/fintech" element={<PlaceholderPage title="FinTech Hub" subtitle="Markets, goals, SIP planning and fuel-price what-if tools." icon={BriefcaseBusiness}/>}/>
    <Route path="/settings" element={<PlaceholderPage title="Workspace Settings" subtitle="Manage profile, alerts and data preferences." icon={Settings}/>}/>
  </Routes>
}

export default function App() {
  return <BrowserRouter><DemoDataFeedback/><AppRoutes/></BrowserRouter>
}
