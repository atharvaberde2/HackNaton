'use client'

import { motion } from 'framer-motion'
import { ArrowRight, ArrowLeft } from 'lucide-react'
import { distortionTypes } from '@/lib/demo-data'
import { cn } from '@/lib/utils'
import { Section, SectionHeader } from '@/components/ui/primitives'

type DistortionColor = 'drift' | 'distorted' | 'critical'

const colorMap: Record<
  DistortionColor,
  { text: string; glow: string; border: string; edge: string; arrow: string; ordinal: string }
> = {
  drift: {
    text: 'text-drift',
    glow: 'hover:shadow-glow-drift',
    border: 'hover:border-drift/40',
    edge: 'before:bg-drift',
    arrow: 'text-drift',
    ordinal: 'text-faint/60',
  },
  distorted: {
    text: 'text-distorted',
    glow: 'hover:shadow-glow-distorted',
    border: 'hover:border-distorted/40',
    edge: 'before:bg-distorted',
    arrow: 'text-distorted',
    ordinal: 'text-faint/60',
  },
  critical: {
    text: 'text-critical',
    glow: 'hover:shadow-glow-distorted',
    border: 'hover:border-critical/40',
    edge: 'before:bg-critical',
    arrow: 'text-critical',
    ordinal: 'text-faint/60',
  },
}

const ordinals = ['I.', 'II.', 'III.', 'IV.']

function parseExample(example: string): { from: string; to: string } {
  const separators = [' → ', ' -> ', ' => ', ' becomes ']
  for (const sep of separators) {
    if (example.includes(sep)) {
      const [from, ...rest] = example.split(sep)
      return { from: from.trim(), to: rest.join(sep).trim() }
    }
  }
  const mid = Math.floor(example.length / 2)
  return { from: example.slice(0, mid).trim(), to: example.slice(mid).trim() }
}

export function DistortionTypes() {
  return (
    <Section id="distortion" size="md" container="wide">
      <SectionHeader
        eyebrow="The four mutations"
        eyebrowTone="drift"
        title={
          <>
            How meaning <span className="italic text-distorted">mutates</span>.
          </>
        }
        subtitle="Every claim that travels from primary source to your feed is subject to the same four patterns of decay."
        titleSize="xl"
        className="mb-20"
      />

      <div className="mx-auto grid max-w-5xl grid-cols-1 gap-6 md:grid-cols-2">
        {distortionTypes.map((type, i) => {
          const color = (type.color as DistortionColor) ?? 'drift'
          const c = colorMap[color]
          const { from, to } = parseExample(type.example)
          return (
            <motion.article
              key={type.key}
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: '-60px' }}
              transition={{ duration: 0.7, delay: i * 0.08, ease: [0.22, 1, 0.36, 1] }}
              whileHover={{ y: -3 }}
              className={cn(
                'group relative flex flex-col overflow-hidden rounded-2xl border border-border glass p-8 shadow-card transition-all duration-long',
                'before:absolute before:left-0 before:top-0 before:h-full before:w-[2px] before:content-[""]',
                c.edge,
                c.border,
                c.glow,
              )}
            >
              {/* Ordinal row */}
              <div className="mb-6 flex items-start justify-between">
                <span className={cn('font-display text-5xl italic leading-none tracking-tight', c.ordinal)}>
                  {ordinals[i]}
                </span>
                <span className="font-mono text-eyebrow text-faint">{type.key}</span>
              </div>

              {/* Title */}
              <h3 className={cn('mb-4 font-display text-display-sm italic leading-[1] md:text-display-md', c.text)}>
                {type.label}
              </h3>

              {/* Body */}
              <p className="mb-6 text-body-sm leading-relaxed text-dim">{type.description}</p>

              {/* Example row */}
              <div className="mt-auto">
                <div className="mb-2 font-mono text-eyebrow text-faint">Observed in the wild</div>
                <div className="flex items-center gap-3 rounded-lg border border-border/60 bg-surface-2 px-4 py-3">
                  <ArrowLeft className={cn('h-3.5 w-3.5 shrink-0', c.arrow)} aria-hidden />
                  <div className="flex-1 overflow-hidden font-mono text-caption leading-relaxed text-ink">
                    <span className="text-dim">{from}</span>
                    <span className={cn('mx-2', c.arrow)} aria-hidden>→</span>
                    <span>{to}</span>
                  </div>
                  <ArrowRight className={cn('h-3.5 w-3.5 shrink-0', c.arrow)} aria-hidden />
                </div>
              </div>
            </motion.article>
          )
        })}
      </div>

      <motion.p
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        transition={{ duration: 0.8, delay: 0.3 }}
        className="mx-auto mt-16 max-w-3xl text-center font-display text-sm italic text-faint"
      >
        Distortion is measured as semantic distance between the extracted claim at node N and
        node 1 of the chain.
      </motion.p>
    </Section>
  )
}

export default DistortionTypes
