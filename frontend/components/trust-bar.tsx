'use client'

import { motion } from 'framer-motion'
import { Database, FileSearch, Layers, BookOpen, ShieldAlert, FileText } from 'lucide-react'
import { dataSources } from '@/lib/demo-data'
import { cn } from '@/lib/utils'
import { Section, SectionHeader } from '@/components/ui/primitives'

const iconCycle = [Database, FileSearch, Layers, BookOpen, ShieldAlert, FileText]

export function TrustBar() {
  return (
    <Section id="sources" size="sm" container="wide">
      <SectionHeader
        eyebrow="Data layer"
        eyebrowTone="ice"
        title="Every chain we build rests on public, citable, machine-readable science."
        titleSize="lg"
        align="center"
        className="mb-14 items-center text-center"
      />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
        {dataSources.map((source, i) => {
          const Icon = iconCycle[i % iconCycle.length]
          return (
            <motion.div
              key={source.name}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: '-40px' }}
              transition={{ duration: 0.6, delay: i * 0.06, ease: [0.22, 1, 0.36, 1] }}
              className={cn(
                'group relative flex flex-col gap-3 overflow-hidden rounded-xl border border-border glass p-5 shadow-card transition-all duration-long',
                'hover:border-border-bright hover:shadow-glow-ice',
              )}
            >
              <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-px overflow-hidden">
                <div className="shimmer-line absolute inset-0 opacity-0 transition-opacity duration-long group-hover:opacity-100" />
              </div>
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-ice/5 ring-1 ring-ice/20">
                <Icon className="h-4 w-4 text-ice" />
              </span>
              <div className="mt-1">
                <div className="text-body-sm font-medium leading-tight text-ink">{source.name}</div>
                <div className="mt-1.5 font-mono text-eyebrow text-faint">{source.count}</div>
              </div>
            </motion.div>
          )
        })}
      </div>

      <motion.p
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        transition={{ duration: 0.8, delay: 0.4 }}
        className="mx-auto mt-12 text-center font-mono text-label text-faint"
      >
        Including retraction tracking via Retraction Watch — so withdrawn studies light up red in
        the chain.
      </motion.p>
    </Section>
  )
}

export default TrustBar
