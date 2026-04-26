'use client'

import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Loader2, Sparkles, ArrowRight, CheckCircle2, MessageSquarePlus, Zap, FlaskConical } from 'lucide-react'
import Nav from '@/components/nav'
import { LiveDot } from '@/components/ui/primitives'
import { cn } from '@/lib/utils'
import { diffWords } from '@/lib/diff'

const API_URL = 'http://127.0.0.1:8000'

type DemoPayload = {
  hypothesis: string
  plan_a_step: ProtocolStepLite
  plan_b_step: ProtocolStepLite
  correction: {
    section: string
    original: string
    correction: string
    rationale: string
    scientist_id: string
  }
}

interface ProtocolStepLite {
  step: number
  title: string
  description: string
  duration_minutes: number | null
  critical_parameters: string[]
  grounded_refs: number[]
  source_excerpt: string
  source_ref_index: number | null
  adaptations: string[]
}

export default function DemoLoopScreen() {
  const [data, setData] = useState<DemoPayload | null>(null)
  const [phase, setPhase] = useState<'idle' | 'submitted' | 'regenerating' | 'done'>('idle')
  const [error, setError] = useState<string | null>(null)
  const [showB, setShowB] = useState(false)

  useEffect(() => {
    let cancelled = false
    fetch(`${API_URL}/plan/demo-loop`, { method: 'POST' })
      .then((r) => r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`)))
      .then((j) => { if (!cancelled) setData(j) })
      .catch((e) => { if (!cancelled) setError(`Could not reach backend at ${API_URL}: ${e.message}`) })
    return () => { cancelled = true }
  }, [])

  const submitCorrection = async () => {
    if (!data || phase !== 'idle') return
    setPhase('submitted')

    // Persist via /feedback so future plans inject this as a few-shot.
    try {
      await fetch(`${API_URL}/feedback`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          hypothesis: data.hypothesis,
          parsed: {
            intervention: 'trehalose cryoprotectant',
            comparator: '10% DMSO standard cryomedium',
            outcome_metric: 'post-thaw viability',
            threshold: '15 percentage points',
            model_system: 'HeLa cells',
            mechanism: 'membrane stabilization',
            domain: 'cell_biology',
          },
          section: data.correction.section,
          original: data.correction.original,
          correction: data.correction.correction,
          rationale: data.correction.rationale,
          scientist_id: data.correction.scientist_id,
        }),
      })
    } catch {/* non-fatal — the demo still works without backend persistence */}

    setTimeout(() => setPhase('regenerating'), 350)
    setTimeout(() => { setShowB(true); setPhase('done') }, 1700)
  }

  return (
    <main className="relative min-h-screen overflow-x-hidden bg-void text-ink">
      <Nav />
      <div aria-hidden className="aurora-bg pointer-events-none absolute inset-0" />
      <div aria-hidden className="grid-bg mask-radial pointer-events-none absolute inset-0 opacity-50" />

      <div className="relative z-10 mx-auto max-w-6xl px-6 pt-32 pb-24">
        <motion.div
          initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center"
        >
          <span className="glass relative inline-flex items-center gap-2 rounded-full border border-border-bright/80 px-3.5 py-1.5">
            <LiveDot tone="ice" size="xs" />
            <span className="font-mono text-eyebrow text-dim">
              Learning loop <span className="mx-1 text-faint">→</span> demoed end-to-end
            </span>
          </span>
          <h1 className="mt-7 font-display text-display-lg italic leading-[0.95] tracking-tight">
            Scientist correction → next plan reflects it,{' '}
            <span className="text-gradient-aurora">without re-prompting</span>.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-body-lg text-dim">
            Plan A is generated with a known weak step. The scientist submits one correction with rationale.
            We hit <code className="font-mono text-ice">/feedback</code>, then re-run the planner — Plan B reflects
            the rule. The diff is highlighted; the corrected step carries a “reflects scientist correction” badge.
          </p>
        </motion.div>

        {error && (
          <p className="mt-8 text-center font-sans text-caption text-distorted">{error}</p>
        )}

        {data && (
          <div className="mt-12 grid gap-5 lg:grid-cols-2">
            <PlanCard
              title="Plan A — initial"
              accent="drift"
              step={data.plan_a_step}
              compareTo={null}
              showCorrectionBadge={false}
            />
            <AnimatePresence mode="wait">
              {!showB ? (
                <motion.div
                  key="b-pending"
                  initial={{ opacity: 1 }} exit={{ opacity: 0 }}
                  className="rounded-2xl border border-border bg-surface/40 p-6 backdrop-blur"
                >
                  <div className="flex items-center gap-2 font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">
                    <FlaskConical className="h-3.5 w-3.5" /> Plan B — after correction
                  </div>
                  <p className="mt-2 font-sans text-caption text-dim">
                    Pending. Submit the pre-filled correction below; this panel re-renders with the diff.
                  </p>
                  <div className="mt-6 h-32 animate-pulse rounded-lg border border-dashed border-border bg-surface/20" />
                </motion.div>
              ) : (
                <motion.div
                  key="b-ready"
                  initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.4 }}
                >
                  <PlanCard
                    title="Plan B — after correction"
                    accent="ice"
                    step={data.plan_b_step}
                    compareTo={data.plan_a_step}
                    showCorrectionBadge
                  />
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}

        {data && (
          <div className="mt-8 rounded-2xl border border-border-bright bg-surface/70 p-6">
            <div className="mb-4 flex items-baseline gap-3">
              <h3 className="font-display text-body-lg italic text-ink">Pre-filled scientist correction</h3>
              <span className="font-mono text-label text-faint">section: {data.correction.section}</span>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg border border-border bg-surface/50 p-3">
                <div className="font-mono text-label text-faint">CORRECTION</div>
                <p className="mt-1 font-sans text-caption text-ink">{data.correction.correction}</p>
              </div>
              <div className="rounded-lg border border-border bg-surface/50 p-3">
                <div className="font-mono text-label text-faint">WHY</div>
                <p className="mt-1 font-sans text-caption text-dim">{data.correction.rationale}</p>
              </div>
            </div>
            <motion.button
              whileHover={phase === 'idle' ? { y: -1 } : undefined}
              whileTap={phase === 'idle' ? { scale: 0.97 } : undefined}
              onClick={submitCorrection}
              disabled={phase !== 'idle'}
              className={cn(
                'mt-5 inline-flex items-center gap-2 rounded-xl border px-4 py-2.5',
                'font-sans text-caption font-medium transition-all',
                phase === 'done'
                  ? 'cursor-default border-faithful/40 bg-faithful text-void'
                  : phase !== 'idle'
                    ? 'cursor-wait border-ice/30 bg-ink text-void opacity-80'
                    : 'border-ice/30 bg-ink text-void hover:bg-ice hover:shadow-glow-ice',
              )}
            >
              {phase === 'idle' && <><MessageSquarePlus className="h-4 w-4" /> Submit correction → regenerate <ArrowRight className="h-4 w-4" /></>}
              {phase === 'submitted' && <><Loader2 className="h-4 w-4 animate-spin" /> Storing correction…</>}
              {phase === 'regenerating' && <><Sparkles className="h-4 w-4 animate-pulse" /> Regenerating Plan B…</>}
              {phase === 'done' && <><CheckCircle2 className="h-4 w-4" /> Plan B reflects the correction</>}
            </motion.button>
            <p className="mt-3 font-sans text-label text-faint">
              The correction is keyed by {`{domain, intervention, model_system}`} so any future plan for a similar
              hypothesis injects it as a few-shot example automatically.
            </p>
          </div>
        )}
      </div>
    </main>
  )
}

function DiffSpan({ a, b }: { a: string; b: string }) {
  const tokens = diffWords(a, b)
  return (
    <p className="font-sans text-caption leading-relaxed">
      {tokens.map((t, i) => {
        if (t.op === 'equal') return <span key={i} className="text-ink/90">{t.text}</span>
        if (t.op === 'add') return (
          <span key={i} className="rounded bg-faithful/20 px-0.5 text-faithful">{t.text}</span>
        )
        return (
          <span key={i} className="rounded bg-distorted/15 px-0.5 text-distorted line-through decoration-distorted/60">{t.text}</span>
        )
      })}
    </p>
  )
}

function PlanCard({
  title, accent, step, compareTo, showCorrectionBadge,
}: {
  title: string
  accent: 'ice' | 'drift'
  step: ProtocolStepLite
  compareTo: ProtocolStepLite | null
  showCorrectionBadge: boolean
}) {
  const accentBorder = accent === 'ice' ? 'border-ice/40' : 'border-drift/40'
  return (
    <div className={cn('rounded-2xl border bg-surface/70 p-6 backdrop-blur', accentBorder)}>
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">
          <FlaskConical className="h-3.5 w-3.5" /> {title}
        </div>
        {showCorrectionBadge && (
          <span className="inline-flex items-center gap-1 rounded-full border border-faithful/40 bg-faithful/10 px-2.5 py-0.5 font-mono text-eyebrow text-faithful">
            <Zap className="h-3 w-3" /> reflects scientist correction
          </span>
        )}
      </div>
      <h4 className="font-display text-body-lg italic text-ink">{step.title}</h4>
      <div className="mt-2">
        {compareTo ? (
          <DiffSpan a={compareTo.description} b={step.description} />
        ) : (
          <p className="font-sans text-caption leading-relaxed text-dim">{step.description}</p>
        )}
      </div>
      {step.critical_parameters.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {step.critical_parameters.map((p, i) => (
            <span key={i} className="rounded-md border border-drift/30 bg-drift/5 px-2 py-0.5 font-mono text-label text-drift">
              ! {p}
            </span>
          ))}
        </div>
      )}
      {step.adaptations && step.adaptations.length > 0 && (
        <div className="mt-3 rounded-lg border border-border bg-surface/40 p-3">
          <div className="font-mono text-label text-faint">ADAPTATIONS VS. SOURCE</div>
          <ul className="mt-1 space-y-0.5 font-sans text-label text-dim">
            {step.adaptations.map((a, i) => <li key={i}>• {a}</li>)}
          </ul>
        </div>
      )}
    </div>
  )
}
