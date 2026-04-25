'use client'

import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowLeft,
  ArrowRight,
  ChevronDown,
  ExternalLink,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  FlaskConical,
  FileText,
  Newspaper,
  Shield,
  BookOpen,
  Globe,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Eyebrow, Pill, LiveDot, type Tone } from '@/components/ui/primitives'

/* -------------------------------- types -------------------------------- */

export type VerdictLabel = 'SUPPORTED' | 'REFUTED' | 'UNCERTAIN'

export interface EvidenceChunk {
  id: string
  url: string
  text: string
  source_type: string
  stance: 'SUPPORTS' | 'REFUTES' | 'NEUTRAL'
  speech_type: 'ASSERTION' | 'REPORTING' | 'CONDITIONAL'
  source_prior: number
  evidence_prior: number
  weight: number
}

export interface SubClaimResult {
  sub_claim: string
  verdict: VerdictLabel
  confidence: number
  reasoning: string
  stronger_side: 'SUPPORTING' | 'REFUTING' | 'EQUAL'
  llm_confidence: number
  auth_verdict: string
  auth_confidence: number
  penalty_auth: number
  penalty_asymmetry: number
  supporting_chunks: EvidenceChunk[]
  refuting_chunks: EvidenceChunk[]
  scholarly_sup_yield: number
  scholarly_ref_yield: number
}

export interface RetrievalStats {
  web_supportive_yield: number
  web_refutative_yield: number
  scholarly_supportive_yield: number
  scholarly_refutative_yield: number
}

export interface AnalyzeResponse {
  claim: string
  sub_claims: SubClaimResult[]
  overall_verdict: VerdictLabel
  overall_confidence: number
  retrieval_stats: RetrievalStats
  refuting_source_ids: string[]
  timeline: unknown | null
  latency_ms: number
  cost_usd: number
}

interface ResultsViewProps {
  data: AnalyzeResponse
  onReset: () => void
}

/* ------------------------------ style maps ------------------------------ */

const verdictStyles: Record<
  VerdictLabel,
  { tone: Tone; icon: typeof CheckCircle2; label: string; hex: string; glow: string }
> = {
  SUPPORTED: {
    tone: 'faithful',
    icon: CheckCircle2,
    label: 'Supported',
    hex: '#22E2A5',
    glow: '0 0 80px rgba(34, 226, 165, 0.25)',
  },
  REFUTED: {
    tone: 'distorted',
    icon: XCircle,
    label: 'Refuted',
    hex: '#FF4B5C',
    glow: '0 0 80px rgba(255, 75, 92, 0.25)',
  },
  UNCERTAIN: {
    tone: 'drift',
    icon: AlertTriangle,
    label: 'Uncertain',
    hex: '#F5B544',
    glow: '0 0 80px rgba(245, 181, 68, 0.22)',
  },
}

const stanceStyles: Record<
  'SUPPORTS' | 'REFUTES' | 'NEUTRAL',
  { tone: Tone; label: string; hex: string; icon: typeof CheckCircle2 }
> = {
  SUPPORTS: { tone: 'faithful', label: 'Supports', hex: '#22E2A5', icon: CheckCircle2 },
  REFUTES:  { tone: 'distorted', label: 'Refutes', hex: '#FF4B5C', icon: XCircle },
  NEUTRAL:  { tone: 'drift', label: 'Neutral', hex: '#F5B544', icon: AlertTriangle },
}

const sourceIcons: Record<string, React.ComponentType<{ className?: string }>> = {
  systematic_review: FlaskConical,
  meta_analysis:     FlaskConical,
  primary_paper:     FlaskConical,
  major_body:        Shield,
  government_doc:    Shield,
  encyclopedia:      BookOpen,
  news:              Newspaper,
  blog:              FileText,
  web:               Globe,
}

function pickSourceIcon(t: string) {
  return sourceIcons[t?.toLowerCase?.()] || Globe
}

function hostOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return ''
  }
}

/* ------------------------------ subcomponents ------------------------------ */

function VerdictHeadline({
  verdict,
  confidence,
  claim,
  latencyMs,
  subClaimCount,
}: {
  verdict: VerdictLabel
  confidence: number
  claim: string
  latencyMs: number
  subClaimCount: number
}) {
  const vs = verdictStyles[verdict]
  const VIcon = vs.icon

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.8, delay: 0.2, ease: [0.22, 1, 0.36, 1] }}
      className="glass-strong relative mb-12 overflow-hidden rounded-3xl border p-8 shadow-card md:p-12"
      style={{ borderColor: `${vs.hex}40`, boxShadow: vs.glow }}
    >
      <div
        aria-hidden
        className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full blur-3xl"
        style={{ backgroundColor: `${vs.hex}18` }}
      />
      <div aria-hidden className="shimmer-line pointer-events-none absolute inset-x-0 top-0 h-px" />

      <div className="relative">
        <Eyebrow tone="neutral" variant="plain" className="mb-6">
          claim verdict
        </Eyebrow>

        <div className="flex items-start gap-5">
          <div
            className={cn(
              'flex h-20 w-20 items-center justify-center rounded-3xl border-2 md:h-24 md:w-24',
              `bg-${vs.tone}/10`,
            )}
            style={{ borderColor: `${vs.hex}66` }}
          >
            <VIcon
              className="h-10 w-10 md:h-12 md:w-12"
              style={{ color: vs.hex }}
              aria-hidden
            />
          </div>
          <div className="min-w-0">
            <div
              className="font-display text-5xl italic leading-none md:text-6xl"
              style={{ color: vs.hex, textShadow: `0 0 50px ${vs.hex}55` }}
            >
              {vs.label}
            </div>
            <div className="mt-3 font-mono text-label text-dim">
              <span className="num">{Math.round(confidence * 100)}%</span>
              <span className="ml-1 text-faint">confidence</span>
              <span className="mx-2 text-faint">·</span>
              <span className="text-faint">
                {subClaimCount} sub-claim{subClaimCount === 1 ? '' : 's'}
              </span>
              <span className="mx-2 text-faint">·</span>
              <span className="text-faint num">{latencyMs} ms</span>
            </div>
          </div>
        </div>

        <blockquote className="mt-8 border-l-2 border-border-bright/60 pl-5 font-display text-body-lg italic leading-relaxed text-ink/90 md:text-lead">
          &ldquo;{claim}&rdquo;
        </blockquote>
      </div>
    </motion.div>
  )
}

function RetrievalStatsStrip({ stats }: { stats: RetrievalStats }) {
  const items: Array<{ label: string; value: number; tone: Tone }> = [
    { label: 'web · supporting', value: stats.web_supportive_yield, tone: 'faithful' },
    { label: 'web · refuting', value: stats.web_refutative_yield, tone: 'distorted' },
    { label: 'scholarly · supporting', value: stats.scholarly_supportive_yield, tone: 'faithful' },
    { label: 'scholarly · refuting', value: stats.scholarly_refutative_yield, tone: 'distorted' },
  ]
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.7, delay: 0.35 }}
      className="mb-12 grid grid-cols-2 gap-3 md:grid-cols-4"
    >
      {items.map((it) => (
        <div
          key={it.label}
          className="glass rounded-xl border border-border-bright p-4"
        >
          <div className="font-mono text-eyebrow text-faint">{it.label}</div>
          <div
            className={cn(
              'mt-2 font-mono text-2xl num',
              it.tone === 'faithful' ? 'text-faithful' : 'text-distorted',
            )}
          >
            {it.value}
          </div>
        </div>
      ))}
    </motion.div>
  )
}

function EvidenceCard({ chunk, accent }: { chunk: EvidenceChunk; accent: 'faithful' | 'distorted' }) {
  const Icon = pickSourceIcon(chunk.source_type)
  const hex = accent === 'faithful' ? '#22E2A5' : '#FF4B5C'
  const host = hostOf(chunk.url)
  const weightPct = Math.min(100, Math.round(chunk.weight * 100))

  return (
    <motion.li
      initial={{ opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-40px' }}
      transition={{ duration: 0.5 }}
      className="rounded-xl border border-border-bright/60 bg-surface-2/50 p-4"
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-2">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-border-bright bg-surface-3">
            <Icon className="h-3.5 w-3.5 text-ice" aria-hidden />
          </span>
          <div className="min-w-0">
            <div className="font-mono text-eyebrow text-faint">{chunk.source_type}</div>
            <div className="truncate font-mono text-[10px] text-faint/80">{host || chunk.id}</div>
          </div>
        </div>
        {chunk.url && (
          <a
            href={chunk.url}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Open source"
            className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-border bg-surface-2 text-faint transition-colors hover:border-ice/30 hover:text-ice"
          >
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>

      <blockquote
        className="mt-3 rounded-lg border-l-2 bg-surface-3/60 px-3 py-2 font-display text-body-sm italic leading-relaxed text-ink/90"
        style={{ borderLeftColor: hex }}
      >
        &ldquo;{chunk.text.slice(0, 320)}{chunk.text.length > 320 ? '…' : ''}&rdquo;
      </blockquote>

      <div className="mt-3 flex items-center gap-3">
        <span className="font-mono text-eyebrow text-faint">weight</span>
        <div className="relative h-1 flex-1 overflow-hidden rounded-full bg-surface-3">
          <motion.div
            initial={{ width: 0 }}
            whileInView={{ width: `${Math.max(weightPct, 2)}%` }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
            className="h-full rounded-full"
            style={{ backgroundColor: hex }}
          />
        </div>
        <span className="font-mono text-[10px] num" style={{ color: hex }}>
          {chunk.weight.toFixed(2)}
        </span>
      </div>

      <div className="mt-2 flex flex-wrap gap-1.5 font-mono text-[10px] text-faint">
        <span className="rounded-full border border-border bg-surface-3/60 px-2 py-0.5">
          src_prior <span className="num text-dim">{chunk.source_prior.toFixed(2)}</span>
        </span>
        <span className="rounded-full border border-border bg-surface-3/60 px-2 py-0.5">
          speech <span className="text-dim">{chunk.speech_type.toLowerCase()}</span>
        </span>
      </div>
    </motion.li>
  )
}

function EvidenceColumn({
  title,
  items,
  accent,
}: {
  title: string
  items: EvidenceChunk[]
  accent: 'faithful' | 'distorted'
}) {
  const hex = accent === 'faithful' ? '#22E2A5' : '#FF4B5C'
  return (
    <div
      className="rounded-2xl border p-4"
      style={{ borderColor: `${hex}4D`, backgroundColor: `${hex}0A` }}
    >
      <div
        className="mb-3 flex items-center justify-between font-mono text-eyebrow"
        style={{ color: hex }}
      >
        <span>{title}</span>
        <span className="num">{items.length}</span>
      </div>
      {items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border-bright/60 p-4 text-center font-mono text-label italic text-faint">
          no evidence retrieved
        </div>
      ) : (
        <ul className="space-y-3">
          {items.map((c) => (
            <EvidenceCard key={c.id} chunk={c} accent={accent} />
          ))}
        </ul>
      )}
    </div>
  )
}

function TransparencyPanel({ sc }: { sc: SubClaimResult }) {
  const rows: Array<[string, React.ReactNode]> = [
    ['llm confidence', sc.llm_confidence.toFixed(3)],
    ['authority verdict', sc.auth_verdict.toLowerCase()],
    ['authority confidence', sc.auth_confidence.toFixed(3)],
    ['penalty · authority', sc.penalty_auth.toFixed(2) + '×'],
    ['penalty · asymmetry', sc.penalty_asymmetry.toFixed(2) + '×'],
    ['stronger side', sc.stronger_side.toLowerCase()],
    ['scholarly · sup/ref', `${sc.scholarly_sup_yield} / ${sc.scholarly_ref_yield}`],
  ]
  return (
    <div className="mt-4 rounded-xl border border-border-bright/60 bg-surface-2/40 p-4">
      <Eyebrow tone="neutral" variant="plain" className="mb-3">
        confidence breakdown
      </Eyebrow>
      <dl className="grid grid-cols-1 gap-x-6 gap-y-2 sm:grid-cols-2">
        {rows.map(([k, v]) => (
          <div key={k} className="flex items-baseline justify-between border-b border-border/40 pb-1">
            <dt className="font-mono text-eyebrow text-faint">{k}</dt>
            <dd className="font-mono text-label text-ink num">{v}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

function SubClaimCard({ sc, index }: { sc: SubClaimResult; index: number }) {
  const [open, setOpen] = useState(index === 0)
  const vs = verdictStyles[sc.verdict]
  const VIcon = vs.icon
  const strongerKey =
    sc.stronger_side === 'SUPPORTING' ? 'SUPPORTS' : sc.stronger_side === 'REFUTING' ? 'REFUTES' : 'NEUTRAL'
  const strongerStyle = stanceStyles[strongerKey]
  const confidencePct = Math.round(sc.confidence * 100)

  return (
    <motion.article
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.6, delay: index * 0.05, ease: [0.22, 1, 0.36, 1] }}
      className="glass rounded-2xl border border-border-bright p-6 shadow-card md:p-7"
    >
      <header className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
        <div className="min-w-0">
          <Eyebrow tone="neutral" variant="plain" className="mb-2">
            sub-claim {String(index + 1).padStart(2, '0')}
          </Eyebrow>
          <h3 className="font-display text-xl italic leading-snug text-ink md:text-2xl">
            &ldquo;{sc.sub_claim}&rdquo;
          </h3>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <Pill tone={vs.tone} icon={VIcon}>
            {vs.label}
          </Pill>
          <Pill tone="neutral">
            <span className="num">{confidencePct}%</span>
          </Pill>
        </div>
      </header>

      <div className="mt-4">
        <div className="flex items-center justify-between font-mono text-eyebrow text-faint">
          <span>confidence</span>
          <span className="num text-dim">{sc.confidence.toFixed(3)}</span>
        </div>
        <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-surface-3">
          <motion.div
            initial={{ width: 0 }}
            whileInView={{ width: `${Math.max(confidencePct, 2)}%` }}
            viewport={{ once: true }}
            transition={{ duration: 1, ease: [0.22, 1, 0.36, 1] }}
            className="h-full rounded-full"
            style={{ backgroundColor: vs.hex }}
          />
        </div>
      </div>

      {sc.reasoning && (
        <div className="mt-5">
          <Eyebrow tone="neutral" variant="plain" className="mb-2">
            judge reasoning
          </Eyebrow>
          <p className="rounded-xl border border-border/60 bg-surface-2/50 p-4 text-body-sm leading-relaxed text-dim">
            {sc.reasoning}
          </p>
          <div className="mt-2 font-mono text-eyebrow text-faint">
            stronger side ·{' '}
            <span style={{ color: strongerStyle.hex }}>{strongerStyle.label.toLowerCase()}</span>
          </div>
        </div>
      )}

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <EvidenceColumn title="Supporting" items={sc.supporting_chunks} accent="faithful" />
        <EvidenceColumn title="Refuting" items={sc.refuting_chunks} accent="distorted" />
      </div>

      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className={cn(
          'mt-6 inline-flex items-center gap-2 rounded-lg border border-border bg-surface/60 px-3 py-1.5',
          'font-mono text-eyebrow text-dim transition-colors hover:border-ice/30 hover:text-ice',
        )}
      >
        <ChevronDown
          className={cn('h-3.5 w-3.5 transition-transform duration-smooth', open && 'rotate-180')}
        />
        {open ? 'hide breakdown' : 'show breakdown'}
      </button>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            key="breakdown"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
          >
            <TransparencyPanel sc={sc} />
          </motion.div>
        )}
      </AnimatePresence>
    </motion.article>
  )
}

/* -------------------------------- main -------------------------------- */

export default function ResultsView({ data, onReset }: ResultsViewProps) {
  return (
    <section className="relative min-h-screen w-full overflow-hidden bg-void">
      <div aria-hidden className="aurora-bg absolute inset-0" />
      <div aria-hidden className="grid-bg mask-radial absolute inset-0 opacity-60" />
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-gradient-to-b from-void/0 via-void/0 to-void"
      />

      <div className="relative z-10 mx-auto max-w-6xl px-6 pb-20 pt-28 md:pt-32">
        <motion.button
          initial={{ opacity: 0, x: -12 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5 }}
          onClick={onReset}
          className={cn(
            'group mb-10 inline-flex items-center gap-2 rounded-xl border border-border-bright bg-surface/80 px-4 py-2',
            'font-mono text-label text-dim',
            'transition-all duration-smooth hover:border-ice/30 hover:bg-surface-2 hover:text-ink',
          )}
        >
          <ArrowLeft
            className="h-3.5 w-3.5 transition-transform duration-smooth group-hover:-translate-x-0.5"
            aria-hidden
          />
          New search
        </motion.button>

        <VerdictHeadline
          verdict={data.overall_verdict}
          confidence={data.overall_confidence}
          claim={data.claim}
          latencyMs={data.latency_ms}
          subClaimCount={data.sub_claims.length}
        />

        <RetrievalStatsStrip stats={data.retrieval_stats} />

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.45 }}
          className="mb-8"
        >
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-border-bright bg-surface/60 px-3 py-1.5 backdrop-blur-sm">
            <LiveDot tone="ice" size="sm" />
            <span className="font-mono text-eyebrow text-dim">adversarial breakdown</span>
          </div>
          <h2 className="font-display text-2xl leading-tight text-ink md:text-4xl">
            Per sub-claim <span className="italic text-gradient-aurora">two-sided evidence</span>
          </h2>
          <p className="mt-2 font-mono text-label text-faint">
            supportive and refutative buckets retrieved separately · never merged until the judge sees them
          </p>
        </motion.div>

        <div className="space-y-6">
          {data.sub_claims.map((sc, i) => (
            <SubClaimCard key={`${sc.sub_claim}-${i}`} sc={sc} index={i} />
          ))}
        </div>

        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.6, delay: 0.7 }}
          className="mt-20 border-t border-border/60 pt-8 text-center"
        >
          <p className="font-mono text-eyebrow text-faint">
            verdict by gpt-4 judge · authority + asymmetry validators can only reduce confidence
          </p>
          <motion.button
            whileHover={{ y: -1 }}
            whileTap={{ scale: 0.96 }}
            onClick={onReset}
            className={cn(
              'mt-6 inline-flex items-center gap-2 rounded-xl border border-ice/30 bg-ink px-5 py-2.5',
              'font-sans text-caption font-medium text-void',
              'transition-all duration-smooth hover:bg-ice hover:shadow-glow-ice',
            )}
          >
            Trace another claim
            <ArrowRight className="h-3.5 w-3.5" aria-hidden />
          </motion.button>
        </motion.div>
      </div>
    </section>
  )
}
