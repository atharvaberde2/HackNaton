'use client'

import { motion } from 'framer-motion'
import { Scan, Network, Activity } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Section, SectionHeader } from '@/components/ui/primitives'

type Step = {
  number: string
  icon: React.ComponentType<{ className?: string }>
  title: string
  description: string
  accent: 'ice' | 'faithful' | 'distorted'
  motif: 'extract' | 'trace' | 'score'
}

const steps: Step[] = [
  {
    number: '01',
    icon: Scan,
    title: 'Extract the core assertion',
    description:
      'Large language models strip caveats, qualifiers, and hedging to surface the single factual claim being made.',
    accent: 'ice',
    motif: 'extract',
  },
  {
    number: '02',
    icon: Network,
    title: 'Trace the citation chain',
    description:
      'We query Semantic Scholar, PubMed, CrossRef, and OpenAlex to find the earliest paper matching the claim — then walk every citation forward through time.',
    accent: 'faithful',
    motif: 'trace',
  },
  {
    number: '03',
    icon: Activity,
    title: 'Score the distortion',
    description:
      'For each hop, we compute semantic drift and classify the mutation type. The result is a telephone score — how badly the original meaning has decayed.',
    accent: 'distorted',
    motif: 'score',
  },
]

const accentClasses: Record<
  Step['accent'],
  { text: string; glow: string; border: string; bg: string; ring: string }
> = {
  ice: {
    text: 'text-ice',
    glow: 'group-hover:shadow-glow-ice',
    border: 'group-hover:border-ice/30',
    bg: 'bg-ice/5',
    ring: 'ring-ice/20',
  },
  faithful: {
    text: 'text-faithful',
    glow: 'group-hover:shadow-glow-faithful',
    border: 'group-hover:border-faithful/30',
    bg: 'bg-faithful/5',
    ring: 'ring-faithful/20',
  },
  distorted: {
    text: 'text-distorted',
    glow: 'group-hover:shadow-glow-distorted',
    border: 'group-hover:border-distorted/30',
    bg: 'bg-distorted/5',
    ring: 'ring-distorted/20',
  },
}

/* ---------- Motifs ---------- */

function ExtractMotif() {
  return (
    <svg viewBox="0 0 200 60" className="h-12 w-full" fill="none" aria-hidden>
      <rect x="2" y="8" width="70" height="6" rx="1" className="fill-faint/40" />
      <rect x="2" y="20" width="60" height="6" rx="1" className="fill-faint/30" />
      <rect x="2" y="32" width="66" height="6" rx="1" className="fill-faint/40" />
      <rect x="2" y="44" width="50" height="6" rx="1" className="fill-faint/25" />
      <path d="M80 30 L100 30" className="stroke-ice" strokeWidth="1" strokeDasharray="2 2" />
      <path d="M96 26 L100 30 L96 34" className="stroke-ice" strokeWidth="1" fill="none" />
      <rect x="108" y="24" width="88" height="12" rx="2" className="fill-ice/10 stroke-ice/60" strokeWidth="0.8" />
      <circle cx="114" cy="30" r="1.4" className="fill-ice" />
    </svg>
  )
}

function TraceMotif() {
  return (
    <svg viewBox="0 0 200 60" className="h-12 w-full" fill="none" aria-hidden>
      <line x1="20" y1="30" x2="70" y2="14" className="stroke-faithful/50" strokeWidth="1" />
      <line x1="20" y1="30" x2="70" y2="46" className="stroke-faithful/50" strokeWidth="1" />
      <line x1="70" y1="14" x2="120" y2="30" className="stroke-faithful/40" strokeWidth="1" />
      <line x1="70" y1="46" x2="120" y2="30" className="stroke-faithful/40" strokeWidth="1" />
      <line x1="120" y1="30" x2="170" y2="18" className="stroke-faithful/30" strokeWidth="1" />
      <line x1="120" y1="30" x2="170" y2="42" className="stroke-faithful/30" strokeWidth="1" />
      <circle cx="20" cy="30" r="3" className="fill-faithful" />
      <circle cx="70" cy="14" r="2.5" className="fill-faithful/80" />
      <circle cx="70" cy="46" r="2.5" className="fill-faithful/80" />
      <circle cx="120" cy="30" r="2.5" className="fill-faithful/60" />
      <circle cx="170" cy="18" r="2" className="fill-faithful/40" />
      <circle cx="170" cy="42" r="2" className="fill-faithful/40" />
    </svg>
  )
}

function ScoreMotif() {
  return (
    <svg viewBox="0 0 200 60" className="h-12 w-full" fill="none" aria-hidden>
      <defs>
        <linearGradient id="scoreGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#22E2A5" />
          <stop offset="50%" stopColor="#F5B544" />
          <stop offset="100%" stopColor="#FF4B5C" />
        </linearGradient>
      </defs>
      <rect x="4" y="12" width="14" height="42" rx="1" fill="url(#scoreGrad)" fillOpacity="0.9" />
      <rect x="26" y="20" width="14" height="34" rx="1" fill="url(#scoreGrad)" fillOpacity="0.8" />
      <rect x="48" y="16" width="14" height="38" rx="1" fill="url(#scoreGrad)" fillOpacity="0.85" />
      <rect x="70" y="26" width="14" height="28" rx="1" fill="url(#scoreGrad)" fillOpacity="0.75" />
      <rect x="92" y="30" width="14" height="24" rx="1" fill="url(#scoreGrad)" fillOpacity="0.7" />
      <rect x="114" y="22" width="14" height="32" rx="1" fill="url(#scoreGrad)" fillOpacity="0.8" />
      <rect x="136" y="34" width="14" height="20" rx="1" fill="url(#scoreGrad)" fillOpacity="0.65" />
      <rect x="158" y="8" width="14" height="46" rx="1" fill="url(#scoreGrad)" />
      <rect x="180" y="18" width="14" height="36" rx="1" fill="url(#scoreGrad)" fillOpacity="0.9" />
    </svg>
  )
}

function Motif({ kind }: { kind: Step['motif'] }) {
  if (kind === 'extract') return <ExtractMotif />
  if (kind === 'trace') return <TraceMotif />
  return <ScoreMotif />
}

/* ---------- Component ---------- */

export function HowItWorks() {
  return (
    <Section id="how" size="md" container="wide">
      <SectionHeader
        eyebrow="How it works"
        eyebrowTone="ice"
        title={
          <>
            Three steps.
            <br />
            One{' '}
            <span className="relative inline-block italic text-ice">
              autopsy
              <svg
                aria-hidden
                className="absolute -bottom-2 left-0 w-full"
                viewBox="0 0 200 12"
                fill="none"
                preserveAspectRatio="none"
              >
                <path d="M2 8 Q 50 2, 100 6 T 198 4" stroke="#7FE3FF" strokeWidth="1.5" strokeLinecap="round" fill="none" />
              </svg>
            </span>
            .
          </>
        }
        subtitle="From raw claim to fully traced provenance graph in under ten seconds."
        titleSize="xl"
        className="mb-20"
      />

      <div className="grid grid-cols-1 gap-6 md:grid-cols-3 md:gap-7">
        {steps.map((step, i) => {
          const Icon = step.icon
          const c = accentClasses[step.accent]
          return (
            <motion.article
              key={step.number}
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: '-60px' }}
              transition={{ duration: 0.7, delay: i * 0.1, ease: [0.22, 1, 0.36, 1] }}
              className={cn(
                'group relative flex flex-col overflow-hidden rounded-2xl border border-border/80 glass p-7 shadow-card transition-all duration-long',
                c.border,
                c.glow,
              )}
            >
              <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-px overflow-hidden">
                <div className="shimmer-line absolute inset-0 opacity-0 transition-opacity duration-long group-hover:opacity-100" />
              </div>

              <div className="mb-8 flex items-start justify-between">
                <span className="font-mono text-meta text-faint num">{step.number}</span>
                <span
                  className={cn(
                    'flex h-11 w-11 items-center justify-center rounded-xl ring-1 transition-all duration-long',
                    c.bg,
                    c.ring,
                  )}
                >
                  <Icon className={cn('h-5 w-5', c.text)} />
                </span>
              </div>

              <div className="mb-8 rounded-lg border border-border/60 bg-surface-2/60 px-3 py-4">
                <Motif kind={step.motif} />
              </div>

              <h3 className="mb-3 font-display text-2xl italic leading-tight text-ink">{step.title}</h3>
              <p className="text-body-sm leading-relaxed text-dim">{step.description}</p>
            </motion.article>
          )
        })}
      </div>
    </Section>
  )
}

export default HowItWorks
