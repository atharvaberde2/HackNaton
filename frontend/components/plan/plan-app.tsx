'use client'

import { useState, useCallback, useEffect, useRef } from 'react'
import { motion, AnimatePresence, useMotionValue, useTransform, animate, LayoutGroup } from 'framer-motion'
import {
  Sparkles, Loader2, AlertCircle, ArrowRight, FlaskConical,
  ExternalLink, CheckCircle2, AlertTriangle, FileText, ShoppingCart,
  CalendarClock, Target, MessageSquarePlus, X, BookOpen, Zap,
  ShieldCheck, Database, Compass, Microscope, Activity, Quote,
  ListChecks, Search,
} from 'lucide-react'
import Link from 'next/link'
import Nav from '@/components/nav'
import { cn } from '@/lib/utils'
import { LiveDot } from '@/components/ui/primitives'
import { OrderListModal } from '@/components/plan/order-list-modal'
import type {
  ExperimentPlan, NoveltySignal, PlanSection, FeedbackPayload,
  AxisClaim, GradeCertainty, FeasibilityFlag, ClaimAxis,
  ComplianceBadge, EffectSizeHistogram, RealismFlag, RealismSeverity,
  StudyDesignSynopsis,
} from '@/lib/plan-types'

const API_URL = 'http://127.0.0.1:8000'

const sampleHypotheses: { label: string; value: string }[] = [
  { label: 'Cryopreservation',
    value: 'Replacing sucrose with trehalose as a cryoprotectant in the freezing medium will increase post-thaw viability of HeLa cells by at least 15 percentage points compared to the standard DMSO protocol, due to trehalose superior membrane stabilization at low temperatures.' },
  { label: 'Diagnostics',
    value: 'A paper-based electrochemical biosensor functionalized with anti-CRP antibodies will detect C-reactive protein in whole blood at concentrations below 0.5 mg/L within 10 minutes, matching laboratory ELISA sensitivity without requiring sample preprocessing.' },
  { label: 'Gut health',
    value: 'Supplementing C57BL/6 mice with Lactobacillus rhamnosus GG for 4 weeks will reduce intestinal permeability by at least 30% compared to controls, measured by FITC-dextran assay, due to upregulation of tight junction proteins claudin-1 and occludin.' },
  { label: 'Climate',
    value: 'Introducing Sporomusa ovata into a bioelectrochemical system at a cathode potential of -400mV vs SHE will fix CO2 into acetate at a rate of at least 150 mmol/L/day, outperforming current biocatalytic carbon capture benchmarks by at least 20%.' },
]

type TabKey =
  | 'overview' | 'trace' | 'qc' | 'feasibility' | 'protocol'
  | 'materials' | 'timeline' | 'budget' | 'validation'

const tabOrder: { key: TabKey; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { key: 'overview',    label: 'Overview',         icon: FileText },
  { key: 'trace',       label: 'Hypothesis Trace', icon: Compass },
  { key: 'qc',          label: 'Lit QC',           icon: BookOpen },
  { key: 'feasibility', label: 'Feasibility',      icon: ShieldCheck },
  { key: 'protocol',    label: 'Protocol',         icon: FlaskConical },
  { key: 'materials',   label: 'Materials',        icon: ShoppingCart },
  { key: 'timeline',    label: 'Timeline',         icon: CalendarClock },
  { key: 'budget',      label: 'Budget',           icon: ShoppingCart },
  { key: 'validation',  label: 'Validation',       icon: Target },
]

const dataSources = [
  { name: 'OpenAlex',         tag: 'literature' },
  { name: 'Semantic Scholar', tag: 'literature' },
  { name: 'PubMed',           tag: 'literature' },
  { name: 'protocols.io',     tag: 'protocols' },
  { name: 'Nature Protocols', tag: 'protocols' },
  { name: 'Sigma-Aldrich',    tag: 'suppliers' },
  { name: 'Thermo Fisher',    tag: 'suppliers' },
  { name: 'ATCC',             tag: 'suppliers' },
  { name: 'Addgene',          tag: 'suppliers' },
  { name: 'NEB',              tag: 'suppliers' },
]

export default function PlanApp() {
  const [hypothesis, setHypothesis] = useState('')
  const [plan, setPlan] = useState<ExperimentPlan | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<TabKey>('overview')
  const [feedback, setFeedback] = useState<{ section: PlanSection; original: string } | null>(null)
  const planRef = useRef<HTMLDivElement>(null)

  const submit = useCallback(async (text: string) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return
    setError(null)
    setLoading(true)
    setPlan(null)
    try {
      const res = await fetch(`${API_URL}/plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ hypothesis: trimmed }),
      })
      if (!res.ok) {
        const body = await res.text().catch(() => '')
        throw new Error(`Request failed (${res.status})${body ? `: ${body.slice(0, 200)}` : ''}`)
      }
      const json = (await res.json()) as ExperimentPlan
      setPlan(json)
      setTab('overview')
      setTimeout(() => planRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80)
    } catch (err) {
      if (err instanceof TypeError && err.message.includes('fetch')) {
        setError(`Cannot reach planning server. Make sure the backend is running at ${API_URL}.`)
      } else {
        setError(err instanceof Error ? err.message : 'Something went wrong.')
      }
    } finally {
      setLoading(false)
    }
  }, [loading])

  return (
    <main className="relative min-h-screen overflow-x-hidden bg-void text-ink">
      <Nav />

      {/* Ambient layers */}
      <div aria-hidden className="aurora-bg pointer-events-none absolute inset-0" />
      <div aria-hidden className="grid-bg mask-radial pointer-events-none absolute inset-0 opacity-50" />
      <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-px shimmer-line opacity-50" />

      <div className="relative z-10 mx-auto max-w-6xl px-6 pt-32 pb-24">
        {/* ────────── Hero ────────── */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
          className="text-center"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.15 }}
            className="glass relative inline-flex items-center gap-2 rounded-full border border-border-bright/80 px-3.5 py-1.5"
          >
            <span aria-hidden className="absolute -inset-px rounded-full bg-gradient-to-r from-ice/0 via-ice/20 to-plasma/20 opacity-60 blur-md" />
            <LiveDot tone="ice" size="xs" />
            <span className="relative font-mono text-eyebrow text-dim">
              Hypothesis <span className="mx-1 text-faint">→</span> Runnable experiment plan
            </span>
          </motion.div>

          <h1 className="mt-7 font-display text-display-lg italic leading-[0.95] tracking-tight">
            <motion.span initial={{ opacity: 0, y: 18, filter: 'blur(8px)' }} animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} transition={{ duration: 0.8, delay: 0.3 }} className="inline-block text-ink">
              Compress weeks of{' '}
            </motion.span>
            <motion.span initial={{ opacity: 0, y: 18, filter: 'blur(8px)' }} animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} transition={{ duration: 0.9, delay: 0.45 }} className="relative inline-block text-gradient-aurora">
              protocol design
              <motion.svg
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.6, delay: 1.1 }}
                viewBox="0 0 360 16" preserveAspectRatio="none" aria-hidden
                className="absolute -bottom-2 left-0 right-0 h-3 w-full overflow-visible"
              >
                <motion.path
                  d="M2 8 Q 90 2, 180 7 T 358 6"
                  fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"
                  className="text-ice drop-shadow-[0_0_6px_rgba(127,227,255,0.55)]"
                  initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 1.1, delay: 1.0 }}
                />
              </motion.svg>
            </motion.span>
            <motion.span initial={{ opacity: 0, y: 18, filter: 'blur(8px)' }} animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} transition={{ duration: 0.9, delay: 0.6 }} className="inline-block text-ink">
              {' '}into one click.
            </motion.span>
          </h1>

          <motion.p
            initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay: 0.85 }}
            className="mx-auto mt-6 max-w-2xl text-body-lg leading-relaxed text-dim"
          >
            Drop in a scientific hypothesis. Get back a literature novelty check, step-by-step
            protocol grounded in real published methods, materials with{' '}
            <span className="text-ice/90">verified supplier catalog numbers</span>, a phased
            timeline, line-item budget, and statistical validation plan.
          </motion.p>
        </motion.div>

        {/* ────────── Input ────────── */}
        <motion.div
          initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay: 1.05 }}
          className="mt-10"
        >
          <HypothesisInput
            value={hypothesis}
            onChange={(v) => { setHypothesis(v); if (error) setError(null) }}
            onSubmit={submit}
            loading={loading}
          />

          {/* Sample chips */}
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
            <span className="mr-1 font-mono text-eyebrow text-faint">Try</span>
            {sampleHypotheses.map((s, i) => (
              <motion.button
                key={s.label}
                initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 1.2 + i * 0.06 }}
                whileHover={loading ? undefined : { y: -1 }} whileTap={loading ? undefined : { scale: 0.97 }}
                onClick={() => { setHypothesis(s.value); setTimeout(() => submit(s.value), 0) }}
                disabled={loading}
                className={cn(
                  'group relative rounded-full border border-border bg-surface/70 px-3 py-1.5',
                  'transition-all duration-smooth hover:border-ice/40 hover:bg-surface-2',
                  loading && 'cursor-not-allowed opacity-40',
                )}
              >
                <span aria-hidden className="pointer-events-none absolute -inset-px rounded-full bg-gradient-to-r from-ice/0 via-ice/30 to-plasma/30 opacity-0 blur-sm transition-opacity duration-smooth group-hover:opacity-60" />
                <span className="relative font-sans text-caption text-dim transition-colors group-hover:text-ink">{s.label}</span>
              </motion.button>
            ))}
          </div>

          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }}
                className="mt-3 flex items-start gap-2 rounded-xl border border-distorted/30 bg-distorted/10 px-4 py-2.5"
              >
                <AlertCircle className="mt-px h-4 w-4 shrink-0 text-distorted" />
                <span className="font-sans text-caption text-distorted">{error}</span>
              </motion.div>
            )}
          </AnimatePresence>

          <AnimatePresence>{loading && <LoadingTrace />}</AnimatePresence>
        </motion.div>

        {/* ────────── Plan reveal ────────── */}
        <AnimatePresence mode="wait">
          {plan && (
            <motion.section
              ref={planRef}
              key="plan"
              initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
              className="mt-16"
            >
              <PlanHeader plan={plan} />
              {plan.hypothesis_trace?.weakest_axis_callout && (
                <WeakestAxisCallout
                  callout={plan.hypothesis_trace.weakest_axis_callout}
                  certainty={plan.hypothesis_trace.overall_certainty}
                  onClick={() => setTab('trace')}
                />
              )}
              {plan.synopsis && plan.synopsis.rows && plan.synopsis.rows.length > 0 && (
                <SynopsisCard synopsis={plan.synopsis} />
              )}
              <Tabs tab={tab} onChange={setTab} />

              <div className="mt-6">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={tab}
                    initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -4 }}
                    transition={{ duration: 0.28, ease: 'easeOut' }}
                  >
                    {tab === 'overview'    && <OverviewPanel    plan={plan} onCorrect={(s, o) => setFeedback({ section: s, original: o })} />}
                    {tab === 'trace'       && <HypothesisTracePanel plan={plan} />}
                    {tab === 'qc'          && <QCPanel          plan={plan} onCorrect={(o) => setFeedback({ section: 'literature_qc', original: o })} />}
                    {tab === 'feasibility' && <FeasibilityPanel plan={plan} />}
                    {tab === 'protocol'    && <ProtocolPanel    plan={plan} onCorrect={(o) => setFeedback({ section: 'protocol',      original: o })} />}
                    {tab === 'materials'   && <MaterialsPanel   plan={plan} onCorrect={(o) => setFeedback({ section: 'materials',     original: o })} />}
                    {tab === 'timeline'    && <TimelinePanel    plan={plan} onCorrect={(o) => setFeedback({ section: 'timeline',      original: o })} />}
                    {tab === 'budget'      && <BudgetPanel      plan={plan} onCorrect={(o) => setFeedback({ section: 'budget',        original: o })} />}
                    {tab === 'validation'  && <ValidationPanel  plan={plan} onCorrect={(o) => setFeedback({ section: 'validation',    original: o })} />}
                  </motion.div>
                </AnimatePresence>
              </div>
            </motion.section>
          )}
        </AnimatePresence>

        {/* ────────── Trust strip ────────── */}
        {!plan && !loading && (
          <motion.div
            initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay: 1.4 }}
            className="mt-20 border-t border-border/60 pt-10"
          >
            <div className="text-center">
              <span className="font-mono text-eyebrow uppercase tracking-[0.22em] text-faint">
                Grounded in real data sources
              </span>
            </div>
            <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
              {dataSources.map((s, i) => (
                <motion.span
                  key={s.name}
                  initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.4, delay: 1.5 + i * 0.04 }}
                  className="group inline-flex items-center gap-1.5 rounded-md border border-border bg-surface/40 px-2.5 py-1 transition-colors hover:border-ice/30 hover:bg-surface-2/60"
                >
                  <SourceDot tag={s.tag} />
                  <span className="font-mono text-label text-dim group-hover:text-ink">{s.name}</span>
                </motion.span>
              ))}
            </div>
            <div className="mt-6 grid gap-3 text-center sm:grid-cols-3">
              <TrustCard icon={Database}    label="Real catalog #s" value="from supplier product pages" />
              <TrustCard icon={ShieldCheck} label="Cited protocols" value="Europe PMC verbatim methods" />
              <TrustCard icon={Compass}     label="5-axis trace"    value="catches hypothesis-killers pre-bench" />
            </div>
            <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
              <Link
                href="/plan/demo-loop"
                className="group inline-flex items-center gap-2 rounded-full border border-ice/30 bg-surface/70 px-4 py-2 font-mono text-eyebrow text-ice transition-all hover:border-ice/60 hover:bg-ice/10 hover:shadow-glow-ice"
              >
                <Zap className="h-3.5 w-3.5" />
                Demo the learning loop
                <ArrowRight className="h-3 w-3 transition-transform group-hover:translate-x-0.5" />
              </Link>
              <span className="font-mono text-label text-faint">
                See a scientist correction propagate into the next plan — without re-prompting.
              </span>
            </div>
          </motion.div>
        )}
      </div>

      <FeedbackDrawer
        open={!!feedback}
        plan={plan}
        section={feedback?.section}
        original={feedback?.original}
        onClose={() => setFeedback(null)}
      />
    </main>
  )
}

/* ─────────────────────────── Hypothesis input ─────────────────────────── */

function HypothesisInput({
  value, onChange, onSubmit, loading,
}: {
  value: string
  onChange: (v: string) => void
  onSubmit: (v: string) => void
  loading: boolean
}) {
  const [focused, setFocused] = useState(false)
  const canSubmit = value.trim().length > 0 && !loading

  return (
    <div className={cn('group relative rounded-2xl transition-all duration-long', focused && 'shadow-glow-ice')}>
      {/* Animated focus halo */}
      <div
        aria-hidden
        className={cn(
          'pointer-events-none absolute -inset-px rounded-2xl transition-opacity duration-long',
          'bg-gradient-to-r from-ice/40 via-plasma/30 to-faithful/40',
          focused ? 'opacity-100 blur-md' : 'opacity-0',
        )}
      />
      <div
        className={cn(
          'relative rounded-2xl border bg-surface/80 transition-colors duration-long glass-strong',
          focused ? 'border-ice/50 bg-surface-2/90' : 'border-border-bright',
        )}
      >
        <textarea
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          onKeyDown={(e) => {
            if ((e.key === 'Enter' && (e.metaKey || e.ctrlKey)) || (e.key === 'Enter' && !e.shiftKey)) {
              e.preventDefault()
              onSubmit(value)
            }
          }}
          disabled={loading}
          placeholder="e.g. Replacing sucrose with trehalose as a cryoprotectant…"
          rows={4}
          className={cn(
            'w-full resize-none rounded-xl bg-transparent px-5 pt-4 pb-2',
            'font-sans text-body text-ink outline-none placeholder:text-faint/80 caret-ice',
            loading && 'opacity-60',
          )}
        />
        <div className="flex items-center justify-between gap-3 px-4 pb-3">
          <div className="flex items-center gap-2 font-mono text-label text-faint">
            <kbd className="rounded border border-border bg-surface/80 px-1.5 py-0.5 text-[10px] text-dim">Enter</kbd>
            <span>to plan</span>
            <span className="text-faint/50">·</span>
            <span>{value.length} chars</span>
          </div>
          <motion.button
            whileHover={canSubmit ? { y: -1 } : undefined}
            whileTap={canSubmit ? { scale: 0.97 } : undefined}
            transition={{ type: 'spring', stiffness: 320, damping: 22 }}
            onClick={() => onSubmit(value)}
            disabled={!canSubmit}
            className={cn(
              'group/btn relative inline-flex shrink-0 items-center gap-1.5 overflow-hidden rounded-xl border px-4 py-2',
              'font-sans text-caption font-medium text-void',
              'transition-all duration-smooth',
              canSubmit
                ? 'border-ice/30 bg-gradient-to-r from-ink via-ink to-ink hover:from-ice/90 hover:via-ice hover:to-plasma/90 hover:shadow-glow-ice'
                : loading
                  ? 'cursor-wait border-ice/30 bg-ink opacity-80'
                  : 'cursor-not-allowed border-border bg-ink opacity-50',
            )}
          >
            {/* Shimmer sweep on hover */}
            {canSubmit && (
              <span aria-hidden className="pointer-events-none absolute inset-0 -translate-x-full bg-gradient-to-r from-transparent via-white/20 to-transparent transition-transform duration-700 group-hover/btn:translate-x-full" />
            )}
            <span className="relative inline-flex items-center gap-1.5">
              {loading ? (
                <><Loader2 className="h-3.5 w-3.5 animate-spin" /><span>Planning…</span></>
              ) : (
                <><Sparkles className="h-3.5 w-3.5" /><span>Generate plan</span><ArrowRight className="h-3.5 w-3.5 transition-transform duration-smooth group-hover/btn:translate-x-0.5" /></>
              )}
            </span>
          </motion.button>
        </div>
      </div>
    </div>
  )
}

/* ─────────────────────────── Plan header + counters ─────────────────────────── */

function NumberCounter({ value, prefix = '', suffix = '', decimals = 0, duration = 1.0 }: {
  value: number; prefix?: string; suffix?: string; decimals?: number; duration?: number
}) {
  const mv = useMotionValue(0)
  const rounded = useTransform(mv, (v) => `${prefix}${v.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}${suffix}`)
  const [text, setText] = useState(`${prefix}0${suffix}`)
  useEffect(() => {
    const unsub = rounded.on('change', (v) => setText(v))
    const controls = animate(mv, value, { duration, ease: [0.22, 1, 0.36, 1] })
    return () => { controls.stop(); unsub() }
  }, [value, mv, rounded, duration])
  return <span>{text}</span>
}

function Pill({ tone, children }: { tone: 'ice' | 'faithful' | 'distorted' | 'drift' | 'plasma'; children: React.ReactNode }) {
  const cls = {
    ice:       'border-ice/30 bg-ice/10 text-ice',
    faithful:  'border-faithful/30 bg-faithful/10 text-faithful',
    distorted: 'border-distorted/30 bg-distorted/10 text-distorted',
    drift:     'border-drift/30 bg-drift/10 text-drift',
    plasma:    'border-plasma/30 bg-plasma/10 text-plasma',
  }[tone]
  return <span className={cn('inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-eyebrow', cls)}>{children}</span>
}

function PlanHeader({ plan }: { plan: ExperimentPlan }) {
  const g = plan.grounding
  const groundedPct = g.materials_total ? Math.round((g.materials_grounded / g.materials_total) * 100) : 0
  const citedPct    = g.protocol_steps_total ? Math.round((g.protocol_steps_cited / g.protocol_steps_total) * 100) : 0

  return (
    <div className="relative overflow-hidden rounded-2xl border border-border-bright bg-surface/80 p-6 shadow-[0_0_60px_-15px_rgba(127,227,255,0.15)]">
      {/* Decorative corner gradient */}
      <div aria-hidden className="pointer-events-none absolute -right-20 -top-20 h-56 w-56 rounded-full bg-gradient-to-br from-ice/15 via-plasma/8 to-transparent blur-2xl" />

      {/* Top stat row — big animated numbers */}
      <div className="grid gap-4 sm:grid-cols-3">
        <BigStat
          label="Total est. cost"
          value={<NumberCounter prefix="$" value={plan.budget.total_usd} />}
          accent="ice"
        />
        <BigStat
          label="Calendar days"
          value={<><NumberCounter value={plan.timeline.total_days} /><span className="text-faint"> · </span><span className="text-plasma"><NumberCounter value={plan.timeline.critical_path_days} />d crit</span></>}
          accent="plasma"
        />
        <BigStat
          label="Materials verified"
          value={<><NumberCounter value={g.materials_grounded} />/<NumberCounter value={g.materials_total} /><span className="ml-2 text-faint">{groundedPct}%</span></>}
          accent={groundedPct >= 75 ? 'faithful' : groundedPct >= 40 ? 'drift' : 'distorted'}
        />
      </div>

      {/* Pills */}
      <motion.div
        initial="hidden" animate="show"
        variants={{ hidden: {}, show: { transition: { staggerChildren: 0.05, delayChildren: 0.2 } } }}
        className="mt-5 flex flex-wrap items-center gap-2"
      >
        <PillFade><NoveltyPill signal={plan.literature_qc.signal} /></PillFade>
        <PillFade><Pill tone={citedPct >= 50 ? 'faithful' : 'drift'}>{g.protocol_steps_cited}/{g.protocol_steps_total} steps cite refs</Pill></PillFade>
        <PillFade><Pill tone="ice">{plan.protocol.references.length} grounded refs</Pill></PillFade>
        <PillFade><Pill tone="ice">{plan.protocol.steps.length} protocol steps</Pill></PillFade>
        <span className="ml-auto font-mono text-label text-faint">
          generated in {(plan.latency_ms / 1000).toFixed(1)}s
        </span>
      </motion.div>

      {plan.warnings.length > 0 && (
        <div className="mt-5 space-y-1.5">
          {plan.warnings.map((w, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.4 + i * 0.05 }}
              className="flex items-start gap-2 rounded-md border border-drift/20 bg-drift/5 px-3 py-2"
            >
              <AlertTriangle className="mt-px h-3.5 w-3.5 shrink-0 text-drift" />
              <span className="font-sans text-caption text-dim">{w}</span>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  )
}

function PillFade({ children }: { children: React.ReactNode }) {
  return (
    <motion.span variants={{ hidden: { opacity: 0, y: 6 }, show: { opacity: 1, y: 0 } }}>
      {children}
    </motion.span>
  )
}

function BigStat({ label, value, accent }: { label: string; value: React.ReactNode; accent: 'ice' | 'plasma' | 'faithful' | 'drift' | 'distorted' }) {
  const accentRing = {
    ice:       'from-ice/40 via-ice/10 to-transparent',
    plasma:    'from-plasma/40 via-plasma/10 to-transparent',
    faithful:  'from-faithful/40 via-faithful/10 to-transparent',
    drift:     'from-drift/40 via-drift/10 to-transparent',
    distorted: 'from-distorted/40 via-distorted/10 to-transparent',
  }[accent]
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}
      className="relative rounded-xl border border-border bg-surface/60 p-4"
    >
      <div aria-hidden className={cn('pointer-events-none absolute inset-0 rounded-xl bg-gradient-to-br opacity-40', accentRing)} />
      <div className="relative">
        <div className="font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">{label}</div>
        <div className="mt-2 font-display text-display-sm italic leading-none text-ink">{value}</div>
      </div>
    </motion.div>
  )
}

function NoveltyPill({ signal }: { signal: NoveltySignal }) {
  if (signal === 'not_found')          return <Pill tone="faithful"><CheckCircle2 className="h-3 w-3" />Novel — no exact prior work</Pill>
  if (signal === 'similar_work_exists') return <Pill tone="drift"><BookOpen className="h-3 w-3" />Similar work exists</Pill>
  return <Pill tone="distorted"><AlertTriangle className="h-3 w-3" />Exact match found</Pill>
}

/* ─────────────────────────── Tabs (with sliding indicator) ─────────────────────────── */

function Tabs({ tab, onChange }: { tab: TabKey; onChange: (k: TabKey) => void }) {
  return (
    <LayoutGroup id="plan-tabs">
      <div className="mt-8 flex flex-wrap gap-1 rounded-xl border border-border bg-surface/60 p-1">
        {tabOrder.map(({ key, label, icon: Icon }) => {
          const active = tab === key
          return (
            <button
              key={key}
              onClick={() => onChange(key)}
              className={cn(
                'group/tab relative inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2',
                'font-mono text-eyebrow tracking-[0.18em] transition-colors duration-smooth',
                active ? 'text-ink' : 'text-faint hover:text-dim',
              )}
            >
              {active && (
                <motion.span
                  layoutId="tab-indicator"
                  transition={{ type: 'spring', stiffness: 400, damping: 32 }}
                  className="absolute inset-0 rounded-lg border border-border-bright bg-surface-2 shadow-inner-border"
                />
              )}
              <span className="relative z-10 inline-flex items-center gap-1.5">
                <Icon className={cn('h-3 w-3 transition-transform duration-smooth', active ? 'text-ice' : 'group-hover/tab:scale-110')} />
                {label}
              </span>
            </button>
          )
        })}
      </div>
    </LayoutGroup>
  )
}

/* ─────────────────────────── Panel chrome ─────────────────────────── */

function CorrectButton({ onClick }: { onClick: () => void }) {
  return (
    <motion.button
      whileHover={{ y: -1 }} whileTap={{ scale: 0.96 }}
      onClick={onClick}
      className="inline-flex items-center gap-1 rounded-md border border-border bg-surface/60 px-2 py-1 font-mono text-eyebrow text-faint transition-colors hover:border-ice/40 hover:text-ice"
    >
      <MessageSquarePlus className="h-3 w-3" />Correct
    </motion.button>
  )
}

function PanelCard({ title, action, children, className }: {
  title: string; action?: React.ReactNode; children: React.ReactNode; className?: string
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}
      className={cn(
        'group/card relative rounded-xl border border-border bg-surface/70 p-5',
        'transition-all duration-smooth hover:border-border-bright hover:bg-surface/90 hover:shadow-[0_0_40px_-20px_rgba(127,227,255,0.25)]',
        className,
      )}
    >
      <div className="mb-4 flex items-center justify-between gap-3">
        <h3 className="font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">{title}</h3>
        {action}
      </div>
      {children}
    </motion.div>
  )
}

/* ─────────────────────────── Panels ─────────────────────────── */

function OverviewPanel({ plan, onCorrect }: { plan: ExperimentPlan; onCorrect: (s: PlanSection, original: string) => void }) {
  const p = plan.parsed
  const fields: { label: string; key: keyof typeof p }[] = [
    { label: 'Intervention',  key: 'intervention' },
    { label: 'Comparator',    key: 'comparator' },
    { label: 'Model system',  key: 'model_system' },
    { label: 'Outcome',       key: 'outcome_metric' },
    { label: 'Threshold',     key: 'threshold' },
    { label: 'Mechanism',     key: 'mechanism' },
    { label: 'Domain',        key: 'domain' },
  ]
  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-2">
        <PanelCard title="Parsed hypothesis" action={<CorrectButton onClick={() => onCorrect('parsed', JSON.stringify(p, null, 2))} />}>
          <dl className="space-y-2.5">
            {fields.map((f, i) => (
              <motion.div
                key={f.key}
                initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 * i }}
                className="grid grid-cols-[110px_1fr] gap-3"
              >
                <dt className="font-mono text-eyebrow text-faint">{f.label}</dt>
                <dd className="font-sans text-caption text-ink">{p[f.key] || '—'}</dd>
              </motion.div>
            ))}
          </dl>
        </PanelCard>
        <PanelCard title="At a glance">
          <ul className="space-y-3">
            <Stat label="Total cost"     value={<><span className="text-ice">$</span><NumberCounter value={plan.budget.total_usd} /></>} />
            <Stat label="Calendar days"  value={<><NumberCounter value={plan.timeline.total_days} /> <span className="text-faint">({plan.timeline.critical_path_days} crit)</span></>} />
            <Stat label="Protocol steps" value={<NumberCounter value={plan.protocol.steps.length} />} />
            <Stat label="Materials"      value={<><NumberCounter value={plan.materials.length} /> <span className="text-faint">({plan.grounding.materials_grounded} verified)</span></>} />
            <Stat label="Lit QC refs"    value={<NumberCounter value={plan.literature_qc.references.length} />} />
            {plan.pricing && plan.pricing.priced_real > 0 && (
              <Stat label="Live prices"  value={<><NumberCounter value={plan.pricing.priced_real} />/<NumberCounter value={plan.pricing.priced_total} /></>} />
            )}
          </ul>
        </PanelCard>
      </div>

      {plan.realism_flags && plan.realism_flags.length > 0 && (
        <RealismCard flags={plan.realism_flags} />
      )}
      {plan.compliance && plan.compliance.total > 0 && (
        <ComplianceCard compliance={plan.compliance} />
      )}
    </div>
  )
}

const SEVERITY_TONE: Record<RealismSeverity, 'distorted' | 'drift' | 'ice'> = {
  error: 'distorted',
  warning: 'drift',
  info: 'ice',
}

function RealismCard({ flags }: { flags: RealismFlag[] }) {
  const counts = flags.reduce<Record<string, number>>((acc, f) => {
    acc[f.severity] = (acc[f.severity] || 0) + 1
    return acc
  }, {})
  return (
    <PanelCard
      title="PI realism check"
      action={
        <div className="flex items-center gap-1.5">
          {(['error', 'warning', 'info'] as RealismSeverity[]).map((s) => counts[s] ? (
            <span key={s}>
              <Pill tone={SEVERITY_TONE[s]}>{counts[s]} {s}</Pill>
            </span>
          ) : null)}
        </div>
      }
    >
      <ul className="space-y-2">
        {flags.map((f, i) => (
          <motion.li
            key={i}
            initial={{ opacity: 0, x: -4 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.03 }}
            className={cn('rounded-lg border bg-surface/40 p-3',
              f.severity === 'error' ? 'border-distorted/40'
              : f.severity === 'warning' ? 'border-drift/40'
              : 'border-ice/30')}
          >
            <div className="flex items-baseline justify-between gap-3">
              <div>
                <div className="font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">
                  {f.category.replace('_', ' ')}{f.location ? ` · ${f.location}` : ''}
                </div>
                <p className="mt-1 font-sans text-caption text-ink">{f.message}</p>
                {f.suggested_fix && (
                  <p className="mt-1 font-sans text-label text-ice">→ {f.suggested_fix}</p>
                )}
                {f.excerpt && (
                  <p className="mt-1 truncate font-mono text-label text-faint">&ldquo;{f.excerpt}&rdquo;</p>
                )}
              </div>
              <Pill tone={SEVERITY_TONE[f.severity]}>{f.severity}</Pill>
            </div>
          </motion.li>
        ))}
      </ul>
      <p className="mt-3 font-sans text-label text-faint">
        Pure-rule pass — checks rpm-without-×g, buffer pH outside its useful range, missing controls / RRID / STR / IACUC, and stat design completeness.
      </p>
    </PanelCard>
  )
}

function ComplianceCard({ compliance }: { compliance: ComplianceBadge }) {
  const pct = compliance.total ? Math.round((compliance.score / compliance.total) * 100) : 0
  const tone: 'faithful' | 'drift' | 'distorted' = pct >= 75 ? 'faithful' : pct >= 50 ? 'drift' : 'distorted'
  return (
    <PanelCard
      title={`Reporting standard compliance · ${compliance.primary_standard}`}
      action={<Pill tone={tone}>{compliance.score}/{compliance.total} satisfied · {pct}%</Pill>}
    >
      {compliance.summary && (
        <p className="mb-3 font-sans text-caption text-dim">{compliance.summary}</p>
      )}
      <ul className="space-y-1.5">
        {compliance.items.map((it, i) => (
          <li key={i} className="flex items-start gap-2">
            {it.satisfied
              ? <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-faithful" />
              : <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-drift" />}
            <div>
              <div className={cn('font-sans text-caption', it.satisfied ? 'text-ink' : 'text-dim')}>{it.item}</div>
              {it.note && <div className="font-mono text-label text-faint">{it.note}</div>}
            </div>
          </li>
        ))}
      </ul>
    </PanelCard>
  )
}

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <li className="flex items-baseline justify-between border-b border-border/60 pb-2 last:border-b-0">
      <span className="font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">{label}</span>
      <span className="font-display text-body-lg italic text-ink">{value}</span>
    </li>
  )
}

function QCPanel({ plan, onCorrect }: { plan: ExperimentPlan; onCorrect: (original: string) => void }) {
  const qc = plan.literature_qc
  return (
    <PanelCard title="Literature QC" action={<CorrectButton onClick={() => onCorrect(qc.rationale)} />}>
      <div className="mb-4 flex items-start gap-3">
        <NoveltyPill signal={qc.signal} />
        <p className="font-sans text-caption text-dim">{qc.rationale}</p>
      </div>
      {qc.references.length === 0 ? (
        <p className="font-sans text-caption text-faint">No references retrieved.</p>
      ) : (
        <ul className="space-y-3">
          {qc.references.map((r, i) => (
            <motion.li
              key={i}
              initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.07 }}
            >
              <a href={r.url} target="_blank" rel="noreferrer"
                 className="group/ref relative block overflow-hidden rounded-lg border border-border bg-surface/50 p-3 transition-all hover:border-ice/40 hover:bg-surface-2">
                <span aria-hidden className="pointer-events-none absolute inset-y-0 left-0 w-px bg-gradient-to-b from-transparent via-ice/40 to-transparent opacity-0 transition-opacity group-hover/ref:opacity-100" />
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-sans text-caption text-ink group-hover/ref:text-ice">{r.title || '(untitled)'}</div>
                    <div className="mt-0.5 font-mono text-label text-faint">{r.source}{r.year ? ` · ${r.year}` : ''}</div>
                    {r.similarity_note && <div className="mt-1 font-sans text-label text-dim">{r.similarity_note}</div>}
                  </div>
                  <ExternalLink className="mt-px h-3.5 w-3.5 shrink-0 text-faint transition-colors group-hover/ref:text-ice" />
                </div>
              </a>
            </motion.li>
          ))}
        </ul>
      )}
    </PanelCard>
  )
}

function ProtocolPanel({ plan, onCorrect }: { plan: ExperimentPlan; onCorrect: (original: string) => void }) {
  const refs = plan.protocol.references
  return (
    <div className="space-y-4">
      <PanelCard
        title={`Protocol (${plan.protocol.steps.length} steps)`}
        action={<CorrectButton onClick={() => onCorrect(plan.protocol.steps.map(s => `${s.step}. ${s.title}: ${s.description}`).join('\n\n'))} />}
      >
        <ol className="space-y-5">
          {plan.protocol.steps.map((s, idx) => (
            <motion.li
              key={s.step}
              initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: idx * 0.05, duration: 0.4 }}
              className="grid grid-cols-[2.5rem_1fr] gap-4"
            >
              <div className="relative">
                <span aria-hidden className="absolute inset-0 rounded-full bg-gradient-to-br from-ice/30 to-plasma/30 opacity-50 blur-md" />
                <span className="relative flex h-9 w-9 items-center justify-center rounded-full border border-ice/40 bg-surface-2 font-mono text-eyebrow text-ice shadow-inner-border">
                  {s.step}
                </span>
              </div>
              <div>
                <div className="flex flex-wrap items-baseline gap-2">
                  <h4 className="font-display text-body-lg italic text-ink">{s.title}</h4>
                  {s.duration_minutes != null && (
                    <span className="font-mono text-label text-faint">{s.duration_minutes} min</span>
                  )}
                  {s.grounded_refs.map((ri) => {
                    const ref = refs[ri - 1]
                    if (!ref) return null
                    return (
                      <a key={ri} href={ref.url} target="_blank" rel="noreferrer"
                         className="group/ref inline-flex items-center gap-1 rounded-md border border-ice/30 bg-ice/5 px-1.5 py-0.5 font-mono text-label text-ice transition-all hover:bg-ice/15 hover:shadow-[0_0_16px_-2px_rgba(127,227,255,0.5)]">
                        ref {ri}<ExternalLink className="h-2.5 w-2.5 transition-transform group-hover/ref:translate-x-px" />
                      </a>
                    )
                  })}
                </div>
                <p className="mt-1 font-sans text-caption text-dim">{s.description}</p>
                {s.critical_parameters.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {s.critical_parameters.map((p, i) => (
                      <span key={i} className="rounded-md border border-drift/30 bg-drift/5 px-2 py-0.5 font-mono text-label text-drift">
                        ! {p}
                      </span>
                    ))}
                  </div>
                )}
                {s.source_excerpt && (
                  <div className="mt-3 rounded-lg border border-ice/20 bg-ice/5 p-2.5">
                    <div className="flex items-center gap-1.5 font-mono text-label text-ice">
                      <Quote className="h-3 w-3" />
                      VERBATIM FROM {typeof s.source_ref_index === 'number'
                        ? `REF ${s.source_ref_index}`
                        : 'SOURCE'}
                    </div>
                    <p className="mt-1 font-sans text-label italic text-dim">&ldquo;{s.source_excerpt}&rdquo;</p>
                  </div>
                )}
                {s.adaptations && s.adaptations.length > 0 && (
                  <div className="mt-2 rounded-lg border border-border bg-surface/40 p-2.5">
                    <div className="font-mono text-label text-faint">ADAPTATIONS VS. SOURCE</div>
                    <ul className="mt-1 space-y-0.5 font-sans text-label text-dim">
                      {s.adaptations.map((a, i) => <li key={i}>• {a}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            </motion.li>
          ))}
        </ol>
      </PanelCard>

      {refs.length > 0 && (
        <PanelCard title={`Grounding references (${refs.length})`}>
          <ul className="grid gap-2 sm:grid-cols-2">
            {refs.map((r, i) => (
              <motion.li
                key={i}
                initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}
              >
                <a href={r.url} target="_blank" rel="noreferrer"
                   className="group/ref flex h-full items-start justify-between gap-3 rounded-md border border-border bg-surface/40 p-3 transition-all hover:border-ice/40 hover:bg-surface-2">
                  <div className="min-w-0">
                    <div className="font-mono text-label text-faint">[{i + 1}] {r.source}</div>
                    <div className="mt-0.5 truncate font-sans text-caption text-ink group-hover/ref:text-ice">{r.title}</div>
                  </div>
                  <ExternalLink className="mt-px h-3.5 w-3.5 shrink-0 text-faint transition-colors group-hover/ref:text-ice" />
                </a>
              </motion.li>
            ))}
          </ul>
        </PanelCard>
      )}
    </div>
  )
}

function MaterialsPanel({ plan, onCorrect }: { plan: ExperimentPlan; onCorrect: (original: string) => void }) {
  const groundedPct = plan.grounding.materials_total
    ? Math.round((plan.grounding.materials_grounded / plan.grounding.materials_total) * 100)
    : 0
  const pricedReal = plan.pricing?.priced_real ?? 0
  const pricedTotal = plan.pricing?.priced_total ?? plan.materials.length
  const [orderOpen, setOrderOpen] = useState(false)
  return (
    <PanelCard
      title={`Materials (${plan.materials.length})`}
      action={
        <div className="flex flex-wrap items-center gap-2">
          <Pill tone={groundedPct >= 75 ? 'faithful' : 'drift'}>
            {plan.grounding.materials_grounded}/{plan.grounding.materials_total} verified
          </Pill>
          {pricedReal > 0 && (
            <Pill tone="ice">{pricedReal}/{pricedTotal} live-priced</Pill>
          )}
          <button
            onClick={() => setOrderOpen(true)}
            className="inline-flex items-center gap-1 rounded-md border border-ice/30 bg-ice/10 px-2 py-1 font-mono text-eyebrow text-ice transition-colors hover:bg-ice/20"
          >
            <ShoppingCart className="h-3 w-3" /> Order list
          </button>
          <CorrectButton onClick={() => onCorrect(plan.materials.map(m => `${m.name} | ${m.supplier} ${m.catalog_number} | ${m.quantity} | $${m.unit_price_usd}`).join('\n'))} />
          <OrderListModal
            open={orderOpen}
            materials={plan.materials}
            hypothesis={plan.hypothesis}
            onClose={() => setOrderOpen(false)}
          />
        </div>
      }
    >
      <div className="overflow-x-auto">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-border">
              {['', 'Name', 'Category', 'Supplier', 'Catalog #', 'Qty', 'Unit price'].map((h) => (
                <th key={h} className="px-2 pb-2 font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {plan.materials.map((m, i) => (
              <motion.tr
                key={i}
                initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}
                className="group/row border-b border-border/50 transition-colors last:border-b-0 hover:bg-surface-2/40"
              >
                <td className="px-2 py-2.5">
                  {m.catalog_unverified ? (
                    <span title="LLM-suggested, unverified" className="inline-flex h-4 w-4 items-center justify-center rounded-full border border-drift/40 font-mono text-[10px] text-drift">?</span>
                  ) : (
                    <span className="relative inline-flex h-4 w-4 items-center justify-center rounded-full">
                      <span aria-hidden className="absolute inset-0 rounded-full bg-faithful/30 opacity-50 blur-sm" />
                      <CheckCircle2 className="relative h-3.5 w-3.5 text-faithful" />
                    </span>
                  )}
                </td>
                <td className="px-2 py-2.5 font-sans text-caption text-ink">{m.name}</td>
                <td className="px-2 py-2.5 font-mono text-label text-faint">{m.category}</td>
                <td className="px-2 py-2.5 font-sans text-caption text-dim">{m.supplier}</td>
                <td className="px-2 py-2.5">
                  {m.supplier_search_url ? (
                    <a href={m.supplier_search_url} target="_blank" rel="noreferrer"
                       className="inline-flex items-center gap-1 font-mono text-caption text-ice transition-colors hover:text-plasma hover:underline">
                      {m.catalog_number || 'search'}<ExternalLink className="h-2.5 w-2.5 transition-transform group-hover/row:translate-x-px" />
                    </a>
                  ) : (
                    <span className="font-mono text-caption text-faint">{m.catalog_number}</span>
                  )}
                </td>
                <td className="px-2 py-2.5 font-mono text-caption text-dim">{m.quantity}</td>
                <td className="px-2 py-2.5 font-mono text-caption text-ink">
                  <span className="inline-flex items-center gap-1.5">
                    ${m.unit_price_usd.toFixed(2)}
                    <PriceSourceBadge source={m.unit_price_source} />
                  </span>
                </td>
              </motion.tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <td colSpan={6} className="px-2 pt-3 text-right font-mono text-eyebrow text-faint">MATERIALS SUBTOTAL</td>
              <td className="px-2 pt-3 font-mono text-caption text-ink">${plan.budget.materials_usd.toFixed(2)}</td>
            </tr>
          </tfoot>
        </table>
      </div>
    </PanelCard>
  )
}

function TimelinePanel({ plan, onCorrect }: { plan: ExperimentPlan; onCorrect: (original: string) => void }) {
  const total = Math.max(plan.timeline.total_days, 1)
  return (
    <PanelCard
      title={`Timeline (${plan.timeline.total_days} days, ${plan.timeline.critical_path_days}d critical path)`}
      action={<CorrectButton onClick={() => onCorrect(plan.timeline.phases.map(p => `${p.name}: ${p.duration_days}d (deps: ${p.depends_on.join(', ') || 'none'})`).join('\n'))} />}
    >
      <ol className="space-y-4">
        {plan.timeline.phases.map((p, i) => {
          const widthPct = Math.max((p.duration_days / total) * 100, 4)
          return (
            <motion.li
              key={i}
              initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.06 }}
            >
              <div className="mb-1 flex items-baseline justify-between gap-3">
                <div className="flex items-baseline gap-2">
                  <span className="font-display text-body italic text-ink">{p.name}</span>
                  <span className="font-mono text-label text-faint">{p.duration_days}d</span>
                </div>
                {p.depends_on.length > 0 && (
                  <span className="font-mono text-label text-faint">after: {p.depends_on.join(', ')}</span>
                )}
              </div>
              <div className="relative h-2.5 w-full rounded-full border border-border bg-surface/40">
                <motion.div
                  initial={{ width: 0 }} animate={{ width: `${widthPct}%` }} transition={{ duration: 0.7, delay: 0.15 + i * 0.06, ease: [0.22, 1, 0.36, 1] }}
                  className="h-full rounded-full bg-gradient-to-r from-ice/70 via-plasma/60 to-faithful/60 shadow-[0_0_12px_-2px_rgba(127,227,255,0.4)]"
                />
              </div>
              {p.deliverable && (
                <div className="mt-1 font-sans text-label text-dim">→ {p.deliverable}</div>
              )}
            </motion.li>
          )
        })}
      </ol>
    </PanelCard>
  )
}

function BudgetPanel({ plan, onCorrect }: { plan: ExperimentPlan; onCorrect: (original: string) => void }) {
  const b = plan.budget
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <PanelCard title="Categories" action={<CorrectButton onClick={() => onCorrect(b.categories.map(c => `${c.name}: $${c.subtotal_usd}`).join('\n'))} />}>
        <ul className="space-y-3">
          {b.categories.map((c, i) => {
            const pct = b.total_usd ? (c.subtotal_usd / b.total_usd) * 100 : 0
            return (
              <motion.li
                key={i}
                initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}
              >
                <div className="mb-1 flex items-baseline justify-between">
                  <span className="font-mono text-caption text-dim">{c.name}</span>
                  <span className="font-mono text-caption text-ink">${c.subtotal_usd.toLocaleString()}</span>
                </div>
                <div className="relative h-1.5 w-full overflow-hidden rounded-full bg-surface/40">
                  <motion.div
                    initial={{ width: 0 }} animate={{ width: `${pct}%` }} transition={{ duration: 0.7, delay: 0.1 + i * 0.04, ease: [0.22, 1, 0.36, 1] }}
                    className="h-full rounded-full bg-gradient-to-r from-ice/60 to-plasma/60"
                  />
                </div>
              </motion.li>
            )
          })}
          <li className="border-t border-border pt-3">
            <div className="flex items-baseline justify-between">
              <span className="font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">Total</span>
              <span className="font-display text-display-sm italic text-ink">
                <span className="text-ice">$</span><NumberCounter value={b.total_usd} duration={1.2} />
              </span>
            </div>
          </li>
        </ul>
      </PanelCard>
      <PanelCard title="Assumptions">
        <ul className="space-y-2">
          {b.assumptions.map((a, i) => (
            <motion.li
              key={i}
              initial={{ opacity: 0, x: -4 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.05 }}
              className="font-sans text-caption text-dim"
            >
              <span className="text-faint">•</span> {a}
            </motion.li>
          ))}
        </ul>
      </PanelCard>
    </div>
  )
}

function ValidationPanel({ plan, onCorrect }: { plan: ExperimentPlan; onCorrect: (original: string) => void }) {
  const v = plan.validation
  return (
    <PanelCard title="Validation plan" action={<CorrectButton onClick={() => onCorrect(JSON.stringify(v, null, 2))} />}>
      <dl className="space-y-3">
        {[
          ['Primary endpoint',  v.primary_endpoint],
          ['Success criteria',  v.success_criteria],
          ['Failure criteria',  v.failure_criteria],
          ['Statistical test',  v.statistical_test],
          ['Sample size',       v.sample_size_rationale],
        ].map(([label, value], i) => (
          <motion.div
            key={label}
            initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.05 }}
            className="grid grid-cols-[140px_1fr] gap-3"
          >
            <dt className="font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">{label}</dt>
            <dd className="font-sans text-caption text-ink">{value || '—'}</dd>
          </motion.div>
        ))}
        <motion.div
          initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.3 }}
          className="grid grid-cols-[140px_1fr] gap-3"
        >
          <dt className="font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">Controls</dt>
          <dd>
            <ul className="space-y-1">
              {v.controls.map((c, i) => (
                <li key={i} className="font-sans text-caption text-dim">• {c}</li>
              ))}
            </ul>
          </dd>
        </motion.div>
      </dl>
    </PanelCard>
  )
}

/* ─────────────────────────── Hypothesis Trace ─────────────────────────── */

const CERTAINTY_TONE: Record<GradeCertainty, 'faithful' | 'ice' | 'drift' | 'distorted'> = {
  high: 'faithful',
  moderate: 'ice',
  low: 'drift',
  very_low: 'distorted',
}

const CERTAINTY_LABEL: Record<GradeCertainty, string> = {
  high: 'HIGH certainty',
  moderate: 'MODERATE certainty',
  low: 'LOW certainty',
  very_low: 'VERY LOW certainty',
}

const AXIS_LABEL: Record<ClaimAxis, string> = {
  mechanism: 'Mechanism',
  magnitude: 'Magnitude',
  specificity: 'Specificity',
  comparator: 'Comparator',
  operationalization: 'Operationalization',
}

const AXIS_BLURB: Record<ClaimAxis, string> = {
  mechanism: 'Does the proposed pathway produce the predicted effect?',
  magnitude: 'Is the predicted effect size in the published distribution?',
  specificity: 'Does the model system support this — can the intervention reach its site of action?',
  comparator: 'Is the named baseline a real, current standard of practice?',
  operationalization: 'Is the outcome measurable here with a single accepted assay?',
}

function WeakestAxisCallout({ callout, certainty, onClick }: {
  callout: string
  certainty: GradeCertainty
  onClick: () => void
}) {
  const tone = CERTAINTY_TONE[certainty] || 'drift'
  return (
    <motion.button
      initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}
      onClick={onClick}
      className={cn(
        'mt-4 flex w-full items-start gap-3 rounded-xl border px-4 py-3 text-left transition-all',
        tone === 'distorted' ? 'border-distorted/40 bg-distorted/10 hover:bg-distorted/15'
          : tone === 'drift' ? 'border-drift/40 bg-drift/10 hover:bg-drift/15'
          : tone === 'ice'   ? 'border-ice/40 bg-ice/10 hover:bg-ice/15'
                              : 'border-faithful/40 bg-faithful/10 hover:bg-faithful/15',
      )}
    >
      <Compass className={cn('mt-0.5 h-4 w-4 shrink-0',
        tone === 'distorted' ? 'text-distorted'
          : tone === 'drift' ? 'text-drift'
          : tone === 'ice'   ? 'text-ice'
                              : 'text-faithful')} />
      <div className="flex-1">
        <div className="font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">
          Hypothesis trace · {CERTAINTY_LABEL[certainty]}
        </div>
        <div className="mt-1 font-sans text-caption text-ink">{callout}</div>
        <div className="mt-1.5 font-mono text-label text-faint">Click to inspect all five axes →</div>
      </div>
    </motion.button>
  )
}

function HypothesisTracePanel({ plan }: { plan: ExperimentPlan }) {
  const trace = plan.hypothesis_trace
  if (!trace) {
    return (
      <PanelCard title="Hypothesis trace">
        <p className="font-sans text-caption text-faint">No trace was generated for this plan.</p>
      </PanelCard>
    )
  }
  const f = trace.falsifiability
  return (
    <div className="space-y-4">
      <PanelCard title="Falsifiability pre-check">
        <div className="grid gap-3 sm:grid-cols-4">
          <FalsifyTile label="Falsifiable" ok={f.is_falsifiable} />
          <FalsifyTile label="Threshold" ok={f.threshold_operationalized} />
          <FalsifyTile label="Comparator" ok={f.comparator_realistic} />
          <FalsifyTile label="Outcome measurable" ok={f.outcome_measurable} />
        </div>
        {f.issues && f.issues.length > 0 && (
          <ul className="mt-4 space-y-1 font-sans text-caption text-dim">
            {f.issues.map((i, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-drift" /> {i}
              </li>
            ))}
          </ul>
        )}
        {f.suggestion && (
          <p className="mt-3 rounded-lg border border-ice/20 bg-ice/5 px-3 py-2 font-sans text-caption text-ice">
            Suggested rewrite: {f.suggestion}
          </p>
        )}
      </PanelCard>

      {trace.effect_size && <EffectSizeCard effect={trace.effect_size} />}

      <div className="grid gap-4 md:grid-cols-2">
        {trace.sub_claims.map((c, idx) => (
          <AxisClaimCard key={c.axis} claim={c} index={idx} highlighted={c.axis === trace.weakest_axis} />
        ))}
      </div>
    </div>
  )
}

function FalsifyTile({ label, ok }: { label: string; ok: boolean }) {
  return (
    <div className={cn('flex items-center gap-2 rounded-lg border bg-surface/40 px-3 py-2',
      ok ? 'border-faithful/30' : 'border-distorted/30')}>
      {ok
        ? <CheckCircle2 className="h-4 w-4 text-faithful" />
        : <AlertTriangle className="h-4 w-4 text-distorted" />}
      <span className={cn('font-mono text-label uppercase tracking-[0.18em]',
        ok ? 'text-faithful' : 'text-distorted')}>{label}</span>
    </div>
  )
}

function AxisClaimCard({ claim, index, highlighted }: {
  claim: AxisClaim; index: number; highlighted: boolean
}) {
  const tone = CERTAINTY_TONE[claim.certainty] || 'drift'
  const total = claim.supports_count + claim.refutes_count + claim.neutral_count
  const sPct = total ? (claim.supports_count / total) * 100 : 0
  const rPct = total ? (claim.refutes_count / total) * 100 : 0
  const nPct = total ? (claim.neutral_count / total) * 100 : 0
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * 0.07 }}
      className={cn('rounded-xl border bg-surface/70 p-5 transition-colors',
        highlighted ? 'border-distorted/40 shadow-[0_0_50px_-25px_rgba(255,77,109,0.5)]' : 'border-border')}
    >
      <div className="flex items-baseline justify-between gap-3">
        <div>
          <div className="font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">
            {AXIS_LABEL[claim.axis]}{highlighted && ' · weakest'}
          </div>
          <h4 className="mt-1 font-display text-body italic text-ink">{claim.sub_claim}</h4>
          <p className="mt-1 font-sans text-label text-faint">{AXIS_BLURB[claim.axis]}</p>
        </div>
        <Pill tone={tone}>{CERTAINTY_LABEL[claim.certainty]}</Pill>
      </div>

      {total > 0 && (
        <div className="mt-3 flex h-2 w-full overflow-hidden rounded-full border border-border bg-surface/40">
          <div className="bg-faithful/70" style={{ width: `${sPct}%` }} title={`${claim.supports_count} supports`} />
          <div className="bg-distorted/70" style={{ width: `${rPct}%` }} title={`${claim.refutes_count} refutes`} />
          <div className="bg-faint/40" style={{ width: `${nPct}%` }} title={`${claim.neutral_count} neutral`} />
        </div>
      )}
      <div className="mt-1.5 font-mono text-label text-faint">
        {claim.supports_count} supports · {claim.refutes_count} refutes · {claim.neutral_count} neutral
      </div>

      {claim.rationale && (
        <p className="mt-3 font-sans text-caption text-dim">{claim.rationale}</p>
      )}

      {claim.downgrade_reasons && claim.downgrade_reasons.length > 0 && (
        <ul className="mt-3 space-y-0.5 font-sans text-label text-faint">
          {claim.downgrade_reasons.map((r, i) => <li key={i}>· {r}</li>)}
        </ul>
      )}

      {claim.top_evidence && claim.top_evidence.length > 0 && (
        <ul className="mt-4 space-y-2 border-t border-border/60 pt-3">
          {claim.top_evidence.map((e, i) => {
            const stanceTone =
              e.stance === 'refutes' ? 'border-distorted/30 bg-distorted/5'
              : e.stance === 'supports' ? 'border-faithful/30 bg-faithful/5'
              : 'border-border bg-surface/40'
            const stanceText =
              e.stance === 'refutes' ? 'text-distorted'
              : e.stance === 'supports' ? 'text-faithful'
              : 'text-dim'
            return (
              <li key={i} className={cn('rounded-md border p-2.5', stanceTone)}>
                <div className={cn('font-mono text-label uppercase tracking-[0.18em]', stanceText)}>
                  {e.stance}{e.source_year ? ` · ${e.source_year}` : ''}
                </div>
                {e.quote && <p className="mt-1 font-sans text-caption italic text-ink">&ldquo;{e.quote}&rdquo;</p>}
                {e.source_url && (
                  <a href={e.source_url} target="_blank" rel="noreferrer"
                     className="mt-1 inline-flex items-center gap-1 font-mono text-label text-ice hover:underline">
                    {e.source_title?.slice(0, 80) || e.source_url}
                    <ExternalLink className="h-2.5 w-2.5" />
                  </a>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </motion.div>
  )
}

function EffectSizeCard({ effect }: { effect: EffectSizeHistogram }) {
  const maxCount = Math.max(...effect.bins.map((b) => b.count), 1)
  return (
    <PanelCard title={`Reported effect-size distribution (${effect.metric})`}>
      <div className="mb-3 flex flex-wrap items-baseline gap-3">
        <span className="font-mono text-label text-faint">N = {effect.n_papers} papers</span>
        {effect.median_reported != null && (
          <span className="font-mono text-label text-faint">median = {effect.median_reported}</span>
        )}
        {effect.user_predicted_value != null && (
          <span className="font-mono text-label text-ice">your prediction = {effect.user_predicted_value}</span>
        )}
        {effect.user_percentile != null && (
          <span className="font-mono text-label text-plasma">{effect.user_percentile}th percentile</span>
        )}
        <Pill tone={effect.extraction_confidence === 'high' ? 'faithful' : effect.extraction_confidence === 'medium' ? 'ice' : 'drift'}>
          {effect.extraction_confidence} confidence
        </Pill>
      </div>
      <div className="space-y-2">
        {effect.bins.map((b, i) => {
          const pct = (b.count / maxCount) * 100
          return (
            <div key={i}>
              <div className="flex items-baseline justify-between font-mono text-label">
                <span className="text-dim">{b.label}</span>
                <span className="text-faint">n = {b.count}</span>
              </div>
              <div className="relative h-2 w-full overflow-hidden rounded-full bg-surface/40">
                <motion.div
                  initial={{ width: 0 }} animate={{ width: `${pct}%` }} transition={{ duration: 0.7, delay: i * 0.05 }}
                  className="h-full rounded-full bg-gradient-to-r from-ice/60 via-plasma/60 to-faithful/60"
                />
              </div>
              {b.examples.length > 0 && (
                <div className="mt-0.5 truncate font-sans text-label text-faint">
                  e.g. {b.examples.slice(0, 2).join(' · ')}
                </div>
              )}
            </div>
          )
        })}
      </div>
      <p className="mt-4 font-sans text-label text-faint">
        Honest framing: this is the <em>reported</em> effect-size distribution from retrieved abstracts — not a meta-analysis. Confidence reflects how reliably numeric effects could be parsed from the abstracts.
      </p>
    </PanelCard>
  )
}

/* ─────────────────────────── Feasibility ─────────────────────────── */

const VERDICT_TONE: Record<string, 'faithful' | 'drift' | 'distorted' | 'plasma'> = {
  green: 'faithful',
  yellow: 'drift',
  red: 'distorted',
  unknown: 'plasma',
}

function FeasibilityPanel({ plan }: { plan: ExperimentPlan }) {
  const flags = plan.feasibility_flags || []
  if (flags.length === 0) {
    return (
      <PanelCard title="Feasibility checks">
        <p className="font-sans text-caption text-faint">No feasibility checks ran for this plan.</p>
      </PanelCard>
    )
  }
  const overall = flags.find((f) => f.target === 'overall')
  const others = flags.filter((f) => f !== overall)
  return (
    <div className="space-y-4">
      {overall && (
        <PanelCard title="Overall feasibility">
          <div className="flex items-center gap-3">
            <Pill tone={VERDICT_TONE[overall.verdict] || 'drift'}>
              {overall.verdict.toUpperCase()}
            </Pill>
            <span className="font-sans text-caption text-dim">{overall.message}</span>
          </div>
        </PanelCard>
      )}
      <PanelCard title={`Per-dependency checks (${others.length})`}>
        <ul className="space-y-2">
          {others.map((f, i) => (
            <motion.li
              key={i}
              initial={{ opacity: 0, x: -4 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.03 }}
              className={cn('rounded-lg border bg-surface/40 p-3',
                f.verdict === 'red' ? 'border-distorted/40'
                : f.verdict === 'yellow' ? 'border-drift/40'
                : f.verdict === 'green' ? 'border-faithful/40'
                : 'border-border')}
            >
              <div className="flex items-baseline justify-between gap-3">
                <div>
                  <div className="font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">
                    {f.source.replace('_', ' ')}{f.blocking ? ' · BLOCKING' : ''}
                  </div>
                  <div className="mt-0.5 font-sans text-caption text-ink">{f.target}</div>
                </div>
                <Pill tone={VERDICT_TONE[f.verdict] || 'drift'}>{f.verdict}</Pill>
              </div>
              <p className="mt-1.5 font-sans text-caption text-dim">{f.message}</p>
              {f.detail_url && (
                <a href={f.detail_url} target="_blank" rel="noreferrer"
                   className="mt-1.5 inline-flex items-center gap-1 font-mono text-label text-ice hover:underline">
                  Source <ExternalLink className="h-2.5 w-2.5" />
                </a>
              )}
            </motion.li>
          ))}
        </ul>
      </PanelCard>
    </div>
  )
}

/* ─────────────────────────── Synopsis ─────────────────────────── */

function SynopsisCard({ synopsis }: { synopsis: StudyDesignSynopsis }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}
      className="mt-4 rounded-2xl border border-border-bright bg-surface/80 p-6"
    >
      <div className="flex items-baseline justify-between gap-3">
        <div>
          <div className="font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">Study design synopsis</div>
          {synopsis.title && (
            <h3 className="mt-1 font-display text-display-sm italic text-ink">{synopsis.title}</h3>
          )}
        </div>
        <Pill tone="ice">{synopsis.glp_status}</Pill>
      </div>
      <div className="mt-4 grid gap-2 sm:grid-cols-2">
        {synopsis.rows.map((r, i) => (
          <div key={i} className="rounded-lg border border-border bg-surface/50 p-3">
            <div className="font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">{r.label}</div>
            <div className="mt-1 font-sans text-caption text-ink">{r.value}</div>
          </div>
        ))}
      </div>
      {(synopsis.deliverables.length > 0 || synopsis.acceptance_criteria.length > 0) && (
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {synopsis.deliverables.length > 0 && (
            <div className="rounded-lg border border-border bg-surface/40 p-3">
              <div className="flex items-center gap-1.5 font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">
                <ListChecks className="h-3 w-3" /> Deliverables
              </div>
              <ul className="mt-1 space-y-0.5 font-sans text-caption text-dim">
                {synopsis.deliverables.map((d, i) => <li key={i}>· {d}</li>)}
              </ul>
            </div>
          )}
          {synopsis.acceptance_criteria.length > 0 && (
            <div className="rounded-lg border border-border bg-surface/40 p-3">
              <div className="flex items-center gap-1.5 font-mono text-eyebrow uppercase tracking-[0.18em] text-faint">
                <Target className="h-3 w-3" /> Acceptance criteria
              </div>
              <ul className="mt-1 space-y-0.5 font-sans text-caption text-dim">
                {synopsis.acceptance_criteria.map((a, i) => <li key={i}>· {a}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}
      {synopsis.qa_clause && (
        <p className="mt-4 rounded-lg border border-ice/20 bg-ice/5 px-3 py-2 font-sans text-caption text-ice">
          QA: {synopsis.qa_clause}
        </p>
      )}
    </motion.div>
  )
}

/* ─────────────────────────── Price source badge ─────────────────────────── */

function PriceSourceBadge({ source }: { source?: string }) {
  if (!source || source === 'llm_estimate') {
    return (
      <span title="LLM estimate — confirm with supplier" className="inline-flex h-3.5 items-center rounded-sm border border-drift/40 bg-drift/10 px-1 font-mono text-[9px] uppercase tracking-[0.12em] text-drift">
        est
      </span>
    )
  }
  if (source === 'unavailable') {
    return (
      <span className="inline-flex h-3.5 items-center rounded-sm border border-border bg-surface px-1 font-mono text-[9px] uppercase text-faint">
        n/a
      </span>
    )
  }
  // atcc_html / sigma_graphql / thermo_html → real
  return (
    <span title={`Live price from ${source.replace('_', ' ')}`} className="inline-flex h-3.5 items-center gap-0.5 rounded-sm border border-faithful/40 bg-faithful/10 px-1 font-mono text-[9px] uppercase tracking-[0.12em] text-faithful">
      <CheckCircle2 className="h-2.5 w-2.5" /> live
    </span>
  )
}

/* ─────────────────────────── Feedback drawer ─────────────────────────── */

function FeedbackDrawer({
  open, plan, section, original, onClose,
}: {
  open: boolean; plan: ExperimentPlan | null; section?: PlanSection; original?: string; onClose: () => void
}) {
  const [correction, setCorrection] = useState('')
  const [rationale, setRationale] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [done, setDone] = useState(false)

  const submit = async () => {
    if (!plan || !section || !correction.trim()) return
    setSubmitting(true)
    try {
      const payload: FeedbackPayload = {
        hypothesis: plan.hypothesis,
        parsed: plan.parsed,
        section,
        original: original ?? '',
        correction: correction.trim(),
        rationale: rationale.trim(),
      }
      const res = await fetch(`${API_URL}/feedback`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (res.ok) {
        setDone(true)
        setTimeout(() => { onClose(); setCorrection(''); setRationale(''); setDone(false) }, 1400)
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}
            className="fixed inset-0 z-40 bg-void/70 backdrop-blur-sm"
          />
          <motion.aside
            initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }}
            transition={{ type: 'spring', stiffness: 280, damping: 32 }}
            className="fixed inset-y-0 right-0 z-50 w-full max-w-lg overflow-y-auto border-l border-border-bright bg-surface p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between">
              <div>
                <div className="font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">Submit correction</div>
                <h2 className="mt-1 font-display text-display-sm italic text-ink">{section}</h2>
              </div>
              <button onClick={onClose} className="rounded-md border border-border bg-surface/60 p-1.5 text-faint transition-colors hover:text-ink">
                <X className="h-4 w-4" />
              </button>
            </div>

            {original && (
              <div className="mt-4 rounded-lg border border-border bg-surface/40 p-3">
                <div className="font-mono text-label text-faint">CURRENT OUTPUT</div>
                <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap font-mono text-label text-dim">
                  {original.slice(0, 800)}{original.length > 800 ? '…' : ''}
                </pre>
              </div>
            )}

            <div className="mt-4">
              <label className="font-mono text-label text-faint">YOUR CORRECTION</label>
              <textarea
                value={correction} onChange={(e) => setCorrection(e.target.value)} rows={5}
                placeholder="What should this be instead? Be specific."
                className="mt-1.5 w-full rounded-lg border border-border bg-void/40 p-3 font-sans text-caption text-ink outline-none transition-colors focus:border-ice/50"
              />
            </div>
            <div className="mt-3">
              <label className="font-mono text-label text-faint">WHY (so the system learns the rule)</label>
              <textarea
                value={rationale} onChange={(e) => setRationale(e.target.value)} rows={3}
                placeholder="e.g. 5% trehalose alone does not cryoprotect HeLa adequately — empirical from prior experiments."
                className="mt-1.5 w-full rounded-lg border border-border bg-void/40 p-3 font-sans text-caption text-ink outline-none transition-colors focus:border-ice/50"
              />
            </div>

            <motion.button
              whileHover={!submitting && correction.trim() && !done ? { y: -1 } : undefined}
              whileTap={!submitting && correction.trim() && !done ? { scale: 0.97 } : undefined}
              onClick={submit}
              disabled={submitting || !correction.trim() || done}
              className={cn(
                'mt-5 inline-flex w-full items-center justify-center gap-2 rounded-xl border px-4 py-2.5',
                'font-sans text-caption font-medium transition-all',
                done
                  ? 'cursor-default border-faithful/40 bg-faithful text-void'
                  : !correction.trim() || submitting
                    ? 'cursor-not-allowed border-border bg-ink text-void opacity-50'
                    : 'border-ice/30 bg-ink text-void hover:bg-ice hover:shadow-glow-ice',
              )}
            >
              {done
                ? <><CheckCircle2 className="h-4 w-4" />Saved — next similar plan will reflect this</>
                : submitting
                  ? <><Loader2 className="h-4 w-4 animate-spin" />Saving…</>
                  : <><MessageSquarePlus className="h-4 w-4" />Save correction</>}
            </motion.button>

            <p className="mt-3 font-sans text-label text-faint">
              The correction is stored against this experiment&apos;s fingerprint
              (domain + intervention + model system). The next plan for a similar
              hypothesis will receive it as a few-shot example — without re-prompting.
            </p>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  )
}

/* ─────────────────────────── Loading trace (animated stages) ─────────────────────────── */

const LOADING_STAGES = [
  { label: 'Parsing hypothesis',                                    s: 0,  e: 4 },
  { label: 'Searching OpenAlex / Semantic Scholar / PubMed',        s: 4,  e: 12 },
  { label: 'Grounding against protocols.io & Nature Protocols',     s: 6,  e: 14 },
  { label: 'Synthesizing protocol steps with citations',            s: 14, e: 28 },
  { label: 'Looking up real supplier catalog numbers',              s: 28, e: 48 },
  { label: 'Planning timeline · budget · validation',               s: 48, e: 60 },
  { label: 'Finalizing plan',                                       s: 60, e: 70 },
]
const ETA_S = 60

function LoadingTrace() {
  const [elapsed, setElapsed] = useState(0)
  useEffect(() => {
    const t0 = performance.now()
    const id = setInterval(() => setElapsed((performance.now() - t0) / 1000), 120)
    return () => clearInterval(id)
  }, [])
  const pct = Math.min((elapsed / ETA_S) * 100, 96)

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -4 }}
      className="mt-6 overflow-hidden rounded-xl border border-border bg-surface/70 p-5"
    >
      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Loader2 className="h-3.5 w-3.5 animate-spin text-ice" />
          <span className="font-mono text-eyebrow uppercase tracking-[0.2em] text-ice">
            Generating plan
          </span>
        </div>
        <span className="font-mono text-label text-faint">
          {elapsed.toFixed(1)}s / ~{ETA_S}s
        </span>
      </div>

      {/* Progress bar */}
      <div className="relative h-1.5 w-full overflow-hidden rounded-full bg-surface/40">
        <motion.div
          animate={{ width: `${pct}%` }} transition={{ duration: 0.3, ease: 'linear' }}
          className="h-full rounded-full bg-gradient-to-r from-ice/70 via-plasma/70 to-faithful/70"
        />
        <span aria-hidden className="pointer-events-none absolute inset-y-0 left-0 w-32 -translate-x-full bg-gradient-to-r from-transparent via-white/30 to-transparent shimmer-sweep" />
      </div>

      <ul className="mt-4 space-y-1.5">
        {LOADING_STAGES.map((stage, i) => {
          const status: 'done' | 'active' | 'pending' =
            elapsed >= stage.e ? 'done' : elapsed >= stage.s ? 'active' : 'pending'
          return (
            <li key={i} className="flex items-center gap-2">
              {status === 'done' && <CheckCircle2 className="h-3.5 w-3.5 text-faithful" />}
              {status === 'active' && <Loader2 className="h-3.5 w-3.5 animate-spin text-ice" />}
              {status === 'pending' && <span className="h-3.5 w-3.5 rounded-full border border-border" />}
              <span
                className={cn(
                  'font-sans text-caption transition-colors',
                  status === 'done'    ? 'text-dim line-through decoration-border decoration-1' :
                  status === 'active'  ? 'text-ink' :
                                         'text-faint',
                )}
              >
                {stage.label}{status === 'active' && '…'}
              </span>
            </li>
          )
        })}
      </ul>
    </motion.div>
  )
}

/* ─────────────────────────── Trust strip helpers ─────────────────────────── */

function SourceDot({ tag }: { tag: string }) {
  const cls = tag === 'literature'
    ? 'bg-ice'
    : tag === 'protocols'
      ? 'bg-plasma'
      : 'bg-faithful'
  return <span className={cn('h-1.5 w-1.5 rounded-full', cls)} />
}

function TrustCard({ icon: Icon, label, value }: { icon: React.ComponentType<{ className?: string }>; label: string; value: string }) {
  return (
    <motion.div
      whileHover={{ y: -2 }}
      className="group/trust rounded-xl border border-border bg-surface/50 px-4 py-3 transition-colors hover:border-ice/30 hover:bg-surface-2/60"
    >
      <div className="inline-flex items-center gap-2">
        <span className="relative inline-flex h-7 w-7 items-center justify-center rounded-md border border-border-bright bg-surface-2">
          <span aria-hidden className="absolute inset-0 rounded-md bg-ice/10 opacity-0 blur-md transition-opacity group-hover/trust:opacity-100" />
          <Icon className="relative h-3.5 w-3.5 text-ice" />
        </span>
        <span className="font-mono text-eyebrow uppercase tracking-[0.18em] text-ink">{label}</span>
      </div>
      <div className="mt-1 font-sans text-caption text-dim">{value}</div>
    </motion.div>
  )
}
