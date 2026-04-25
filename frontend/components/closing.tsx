'use client'

import { motion } from 'framer-motion'
import { ArrowRight, PlayCircle } from 'lucide-react'
import { Eyebrow } from '@/components/ui/primitives'

export function Closing() {
  return (
    <section className="relative w-full overflow-hidden py-section-lg md:py-[12rem]">
      <div aria-hidden className="aurora-bg absolute inset-0" />
      <div aria-hidden className="grid-bg mask-radial absolute inset-0 opacity-60" />
      <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-32 bg-gradient-to-b from-void to-transparent" />
      <div aria-hidden className="pointer-events-none absolute inset-x-0 bottom-0 h-32 bg-gradient-to-t from-void to-transparent" />

      <div className="relative z-10 mx-auto flex max-w-6xl flex-col items-center gap-10 px-6 text-center">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: '-80px' }}
          transition={{ duration: 0.6 }}
        >
          <Eyebrow tone="neutral" variant="plain">The closing line</Eyebrow>
        </motion.div>

        <div className="flex flex-col items-center gap-3 md:gap-4">
          <motion.p
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: '-80px' }}
            transition={{ duration: 0.8, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
            className="font-display text-display-2xl italic leading-[0.95] tracking-tight text-dim"
          >
            SourceChain does not
          </motion.p>

          <motion.p
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: '-80px' }}
            transition={{ duration: 0.8, delay: 0.25, ease: [0.22, 1, 0.36, 1] }}
            className="font-display text-display-2xl italic leading-[0.95] tracking-tight text-dim"
          >
            fact-check the internet.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: '-80px' }}
            transition={{ duration: 1.2, delay: 0.55, ease: [0.22, 1, 0.36, 1] }}
            className="mt-6 md:mt-10"
          >
            <motion.h2
              animate={{
                textShadow: [
                  '0 0 40px rgba(127,227,255,0.15)',
                  '0 0 80px rgba(127,227,255,0.35)',
                  '0 0 40px rgba(127,227,255,0.15)',
                ],
              }}
              transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }}
              className="font-display text-display-2xl italic leading-[0.9] tracking-tight text-gradient-aurora md:text-[clamp(4rem,10vw,9rem)]"
            >
              It autopsies it.
            </motion.h2>
          </motion.div>
        </div>

        {/* CTA */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: '-60px' }}
          transition={{ duration: 0.7, delay: 1.0 }}
          className="mt-14 flex flex-col items-center gap-6"
        >
          <motion.button
            whileHover={{ scale: 1.03, y: -1 }}
            whileTap={{ scale: 0.97 }}
            transition={{ type: 'spring', stiffness: 300, damping: 20 }}
            className="group inline-flex items-center gap-3 rounded-full bg-ice px-9 py-4 font-sans text-body font-medium text-void shadow-glow-ice transition-colors hover:bg-ice/90"
          >
            Get early access
            <ArrowRight className="size-4 transition-transform duration-smooth group-hover:translate-x-1" />
          </motion.button>

          <motion.a
            href="#demo"
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            transition={{ duration: 0.6, delay: 1.2 }}
            className="group inline-flex items-center gap-2 text-body-sm text-dim underline-offset-[6px] transition-colors hover:text-ice hover:underline"
          >
            <PlayCircle className="size-4 opacity-70 transition-opacity group-hover:opacity-100" strokeWidth={1.5} />
            Or — watch the 60-second demo
          </motion.a>
        </motion.div>

        {/* Final tag */}
        <motion.p
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true, margin: '-40px' }}
          transition={{ duration: 0.8, delay: 1.4 }}
          className="mt-20 font-mono text-eyebrow text-faint"
        >
          SOURCECHAIN · FORENSIC CLAIM PROVENANCE · 2026
        </motion.p>
      </div>
    </section>
  )
}

export default Closing
