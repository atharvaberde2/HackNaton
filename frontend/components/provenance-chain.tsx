'use client'

import { motion } from 'framer-motion'
import {
  FlaskConical,
  BookOpen,
  ShieldAlert,
  Newspaper,
  Users,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ArrowRight,
  Quote,
} from 'lucide-react'
import { coffeeChain, type ChainNode } from '@/lib/demo-data'
import { cn } from '@/lib/utils'
import { Eyebrow, LiveDot, Pill } from '@/components/ui/primitives'

type Distortion = ChainNode['distortion']
type SourceType = ChainNode['sourceType']

/* ----------------------------- style maps ----------------------------- */

const distortionStyles: Record<
  Distortion,
  {
    label: string
    text: string
    bg: string
    border: string
    ring: string
    glow: string
    barFrom: string
    barTo: string
    hex: string
  }
> = {
  faithful: {
    label: 'faithful',
    text: 'text-faithful',
    bg: 'bg-faithful/10',
    border: 'border-faithful/30',
    ring: 'ring-faithful/40',
    glow: 'shadow-glow-faithful',
    barFrom: 'from-faithful/80',
    barTo: 'to-faithful',
    hex: '#22E2A5',
  },
  drift: {
    label: 'drift',
    text: 'text-drift',
    bg: 'bg-drift/10',
    border: 'border-drift/30',
    ring: 'ring-drift/40',
    glow: 'shadow-glow-drift',
    barFrom: 'from-drift/80',
    barTo: 'to-drift',
    hex: '#F5B544',
  },
  distorted: {
    label: 'distorted',
    text: 'text-distorted',
    bg: 'bg-distorted/10',
    border: 'border-distorted/30',
    ring: 'ring-distorted/40',
    glow: 'shadow-glow-distorted',
    barFrom: 'from-distorted/80',
    barTo: 'to-distorted',
    hex: '#FF4B5C',
  },
  critical: {
    label: 'critical',
    text: 'text-critical',
    bg: 'bg-critical/10',
    border: 'border-critical/40',
    ring: 'ring-critical/50',
    glow: 'shadow-glow-distorted',
    barFrom: 'from-critical/80',
    barTo: 'to-critical',
    hex: '#E1142F',
  },
}

const distortionIcon: Record<Distortion, React.ComponentType<{ className?: string }>> = {
  faithful: CheckCircle2,
  drift: AlertTriangle,
  distorted: XCircle,
  critical: ShieldAlert,
}

const sourceTypeIcon: Record<SourceType, React.ComponentType<{ className?: string }>> = {
  'primary-study': FlaskConical,
  review: BookOpen,
  regulatory: ShieldAlert,
  news: Newspaper,
  social: Users,
  retraction: CheckCircle2,
}

const sourceTypeLabel: Record<SourceType, string> = {
  'primary-study': 'primary study',
  review: 'review',
  regulatory: 'regulatory',
  news: 'news',
  social: 'social',
  retraction: 'retraction',
}

const romanNumerals = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X']

const mutationMarkers: string[] = [
  '+ context flattened',
  '− dosage removed',
  '× species erased',
  '↺ retraction ignored',
]

/* ------------------------------ NodeCard ------------------------------ */

function NodeCard({ node, index }: { node: ChainNode; index: number }) {
  const style = distortionStyles[node.distortion]
  const DistortionIcon = distortionIcon[node.distortion]
  const SourceIcon = sourceTypeIcon[node.sourceType]
  const isCritical = node.distortion === 'critical' || node.distortion === 'distorted'

  return (
    <motion.article
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.2 }}
      transition={{
        duration: 0.7,
        delay: index * 0.12,
        ease: [0.22, 1, 0.36, 1],
      }}
      whileHover={{ y: -4 }}
      className={cn(
        'group relative flex min-h-[360px] w-[300px] shrink-0 flex-col rounded-2xl border p-6 md:w-[320px]',
        'glass shadow-card transition-shadow duration-long',
        style.border,
        style.glow,
        'hover:shadow-card-hover',
      )}
    >
      {isCritical && (
        <motion.div
          aria-hidden
          className={cn('pointer-events-none absolute inset-0 rounded-2xl ring-1', style.ring)}
          animate={{ opacity: [0.3, 0.75, 0.3] }}
          transition={{ duration: 2.4, repeat: Infinity, ease: 'easeInOut' }}
        />
      )}

      {/* Step ordinal */}
      <span
        aria-hidden
        className={cn(
          'absolute -left-3 -top-3 z-10 flex h-9 w-9 items-center justify-center rounded-full border bg-surface-2 font-display text-base italic text-ink',
          style.border,
          style.glow,
        )}
      >
        {romanNumerals[index]}
      </span>

      {/* Header: year + source icon */}
      <header className="flex items-start justify-between gap-3">
        <span className="font-mono text-3xl tracking-tight text-ink num">{node.year}</span>
        <span
          className={cn(
            'flex h-8 w-8 items-center justify-center rounded-lg border bg-surface-3',
            style.border,
          )}
        >
          <SourceIcon className={cn('h-4 w-4', style.text)} />
        </span>
      </header>

      {/* Badges */}
      <div className="mt-3 flex items-center gap-2">
        <Pill tone={node.distortion === 'critical' ? 'critical' : node.distortion} icon={DistortionIcon}>
          {style.label}
        </Pill>
        <span className="font-mono text-eyebrow text-faint">{sourceTypeLabel[node.sourceType]}</span>
      </div>

      {/* Source */}
      <div className="mt-5">
        <div className="font-mono text-eyebrow text-dim">{node.source}</div>
        <h3 className="mt-1 font-sans text-body-sm font-medium leading-snug text-ink">
          {node.title}
        </h3>
      </div>

      {/* Extracted claim */}
      <figure className="relative mt-5 flex-1">
        <Quote className={cn('absolute -left-1 -top-1 h-4 w-4 opacity-40', style.text)} aria-hidden />
        <blockquote className="pl-4">
          <p className="font-display text-lg italic leading-snug text-ink">
            &ldquo;{node.extractedClaim}&rdquo;
          </p>
        </blockquote>
      </figure>

      {/* Telephone score */}
      <footer className="mt-5 space-y-2">
        <div className="flex items-baseline justify-between">
          <span className="font-mono text-eyebrow text-faint">telephone score</span>
          <span className={cn('font-mono text-xl num', style.text)}>
            {String(node.telephoneScore).padStart(2, '0')}
          </span>
        </div>
        <div className="relative h-1 w-full overflow-hidden rounded-full bg-surface-3">
          <motion.div
            initial={{ width: 0 }}
            whileInView={{ width: `${Math.max(node.telephoneScore, 2)}%` }}
            viewport={{ once: true, amount: 0.4 }}
            transition={{
              duration: 1.1,
              delay: 0.4 + index * 0.12,
              ease: [0.22, 1, 0.36, 1],
            }}
            className={cn('h-full rounded-full bg-gradient-to-r', style.barFrom, style.barTo)}
          />
        </div>
        {node.note && (
          <p className="pt-1 font-mono text-eyebrow leading-relaxed text-faint">{node.note}</p>
        )}
      </footer>
    </motion.article>
  )
}

/* --------------------------------- main -------------------------------- */

export default function ProvenanceChain() {
  const nodes = coffeeChain.nodes
  const finalNode = nodes[nodes.length - 1]
  const peakNode = nodes.reduce((max, n) => (n.telephoneScore > max.telephoneScore ? n : max))

  return (
    <section
      id="chain"
      className="relative isolate w-full overflow-hidden bg-void py-section-sm md:py-section-lg"
    >
      {/* Ambient layers */}
      <div aria-hidden className="grid-bg mask-radial pointer-events-none absolute inset-0 opacity-60" />
      <div aria-hidden className="hairline pointer-events-none absolute inset-x-0 top-0" />
      <div
        aria-hidden
        className="pointer-events-none absolute left-1/2 top-[10%] h-[420px] w-[820px] -translate-x-1/2 rounded-full bg-ice/[0.04] blur-3xl"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute right-[8%] top-[55%] h-[320px] w-[520px] rounded-full bg-distorted/[0.05] blur-3xl"
      />

      <div className="relative mx-auto max-w-7xl px-6">
        {/* Header */}
        <div className="mx-auto flex max-w-3xl flex-col items-center gap-5 text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-border-bright bg-surface/60 px-3 py-1.5 backdrop-blur-sm">
            <LiveDot tone="ice" size="sm" />
            <span className="font-mono text-eyebrow text-dim">live chain trace</span>
          </span>

          <h2 className="font-display text-display-lg text-ink md:text-display-xl">
            Watch a claim <span className="italic">mutate</span> across{' '}
            <span className="text-gradient-aurora italic">40 years.</span>
          </h2>

          <p className="max-w-2xl text-body-lg leading-relaxed text-dim">
            Every citation is a whisper. By the fifth repetition, the original meaning has
            already been rewritten — and nobody noticed.
          </p>

          <div className="mt-2 flex flex-col items-center gap-3 md:flex-row">
            <div className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface/70 px-3 py-2 font-mono text-meta text-dim">
              <span className="text-faint">tracing:</span>
              <span className="text-ice">&ldquo;{coffeeChain.query}&rdquo;</span>
            </div>
            <Pill tone="drift" icon={AlertTriangle} size="md" className="shadow-glow-drift">
              verdict: {coffeeChain.verdict}
            </Pill>
          </div>
        </div>

        {/* Chain */}
        <div className="relative mt-20">
          {/* Rail */}
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 top-1/2 hidden h-px -translate-y-1/2 bg-gradient-to-r from-transparent via-border-bright to-transparent lg:block"
          />

          <div className="relative">
            {/* Scan line */}
            <motion.div
              aria-hidden
              className="pointer-events-none absolute left-0 top-1/2 hidden h-[2px] -translate-y-1/2 bg-gradient-to-r from-transparent via-ice/80 to-transparent blur-[1px] lg:block"
              animate={{ x: ['-5%', '105%'] }}
              transition={{ duration: 6, repeat: Infinity, ease: 'linear', delay: 1.4 }}
              style={{ width: '12%' }}
            />

            <div
              className={cn(
                'relative flex snap-x snap-mandatory gap-6 overflow-x-auto px-1 pb-6 pt-6',
                'lg:grid lg:grid-cols-5 lg:gap-5 lg:overflow-visible lg:px-0',
              )}
            >
              {nodes.map((node, i) => (
                <div key={node.id} className="relative flex snap-center items-stretch lg:snap-align-none">
                  <NodeCard node={node} index={i} />

                  {i < nodes.length - 1 && (
                    <div
                      aria-hidden
                      className="pointer-events-none absolute left-full top-1/2 z-20 hidden h-[2px] w-6 -translate-y-1/2 items-center justify-center lg:flex"
                    >
                      <svg
                        className="absolute inset-0 h-full w-full overflow-visible"
                        viewBox="0 0 100 2"
                        preserveAspectRatio="none"
                      >
                        <defs>
                          <linearGradient id={`grad-${i}`} x1="0%" y1="0%" x2="100%" y2="0%">
                            <stop
                              offset="0%"
                              stopColor={distortionStyles[nodes[i].distortion].hex}
                              stopOpacity="0.9"
                            />
                            <stop
                              offset="100%"
                              stopColor={distortionStyles[nodes[i + 1].distortion].hex}
                              stopOpacity="0.9"
                            />
                          </linearGradient>
                        </defs>
                        <path
                          d="M 0 1 L 100 1"
                          className="chain-path"
                          stroke={`url(#grad-${i})`}
                          strokeWidth="1.5"
                          strokeDasharray="4 3"
                          fill="none"
                        />
                      </svg>

                      <motion.span
                        initial={{ opacity: 0, y: -6 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                        transition={{ delay: 0.8 + i * 0.12, duration: 0.5 }}
                        className="absolute -top-7 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full border border-border-bright bg-surface-2/90 px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider text-faint backdrop-blur-sm"
                      >
                        {mutationMarkers[i]}
                      </motion.span>

                      <ArrowRight className="relative h-3 w-3 text-dim" />
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Punchline */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.4 }}
          transition={{ duration: 0.8, delay: 0.2, ease: [0.22, 1, 0.36, 1] }}
          className="glass-strong relative mt-20 overflow-hidden rounded-3xl border border-border-bright p-8 shadow-card md:p-12"
        >
          <div
            aria-hidden
            className="pointer-events-none absolute -left-20 -top-20 h-60 w-60 rounded-full bg-distorted/10 blur-3xl"
          />
          <div
            aria-hidden
            className="pointer-events-none absolute -bottom-24 -right-12 h-60 w-60 rounded-full bg-faithful/10 blur-3xl"
          />
          <div aria-hidden className="shimmer-line pointer-events-none absolute inset-x-0 top-0 h-px" />

          <div className="relative grid grid-cols-1 items-center gap-10 md:grid-cols-12 md:gap-8">
            <div className="md:col-span-4">
              <Eyebrow tone="neutral" variant="plain">peak distortion</Eyebrow>
              <div className="mt-2 flex items-baseline gap-2">
                <motion.span
                  initial={{ opacity: 0, scale: 0.85 }}
                  whileInView={{ opacity: 1, scale: 1 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.9, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}
                  className="font-display text-7xl italic leading-none text-distorted num md:text-8xl"
                  style={{ textShadow: '0 0 60px rgba(255, 75, 92, 0.35)' }}
                >
                  {peakNode.telephoneScore}
                </motion.span>
                <span className="font-mono text-2xl text-faint num">/100</span>
              </div>
              <div className="mt-3 font-mono text-label text-dim">
                telephone score · node {nodes.indexOf(peakNode) + 1}
              </div>
            </div>

            <div
              aria-hidden
              className="hidden h-32 w-px bg-gradient-to-b from-transparent via-border-bright to-transparent md:col-span-1 md:block md:justify-self-center"
            />

            <div className="md:col-span-7">
              <Quote className="h-5 w-5 text-dim/60" aria-hidden />
              <p className="mt-2 font-display text-2xl leading-snug text-ink md:text-3xl">
                The original said <span className="italic text-faithful">rats</span>. Forty
                years later, <span className="italic text-distorted">2.4 million people</span>{' '}
                shared &ldquo;coffee causes cancer.&rdquo;
              </p>
              <div className="mt-6 flex flex-wrap items-center gap-3">
                <Pill tone="faithful" icon={CheckCircle2}>retraction filed 2016</Pill>
                <Pill tone="distorted" icon={XCircle}>chain still spreading</Pill>
                <span className="font-mono text-eyebrow text-faint">
                  final score: {finalNode.telephoneScore}
                </span>
              </div>
            </div>
          </div>

          <div className="relative mt-10 border-t border-border/60 pt-5">
            <p className="text-center font-mono text-eyebrow text-faint">
              chain computed from 4 public databases · node 5 shows the retraction most
              consumers never saw
            </p>
          </div>
        </motion.div>
      </div>
    </section>
  )
}
