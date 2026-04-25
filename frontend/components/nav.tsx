'use client'

import { motion } from 'framer-motion'
import { GitBranch, ArrowUpRight } from 'lucide-react'
import Link from 'next/link'
import { cn } from '@/lib/utils'
import { LiveDot } from '@/components/ui/primitives'

const navLinks: { label: string; href: string }[] = [
  { label: 'Plan', href: '/' },
  { label: 'Methodology', href: '/methodology' },
]

export function Nav() {
  return (
    <motion.header
      initial={{ y: -16, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1], delay: 0.1 }}
      className="fixed inset-x-0 top-0 z-50"
    >
      {/* Ambient top-edge shimmer */}
      <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-px shimmer-line opacity-60" />

      <div className="glass border-b border-border/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          {/* Wordmark */}
          <Link
            href="/"
            className="group flex items-center gap-2.5 rounded-md focus-visible:outline-none"
            aria-label="SourceChain — home"
          >
            <span className="relative">
              <span aria-hidden className="absolute inset-0 scale-150 rounded-full bg-ice/40 opacity-70 blur-md transition-opacity duration-smooth group-hover:opacity-100" />
              <span className="relative flex h-7 w-7 items-center justify-center rounded-md border border-border-bright bg-surface-2 shadow-inner-border">
                <GitBranch className="h-3.5 w-3.5 text-ice" strokeWidth={2.25} />
              </span>
            </span>

            <span className="flex items-baseline leading-none tracking-tight">
              <span className="font-display text-[1.15rem] italic text-ink">Source</span>
              <span className="font-sans text-[1.05rem] font-medium text-ink">Chain</span>
            </span>
          </Link>

          {/* Center nav */}
          <nav className="hidden items-center gap-1 md:flex" aria-label="Primary">
            {navLinks.map((link) => (
              <Link
                key={link.label}
                href={link.href}
                className={cn(
                  'group relative rounded-md px-3.5 py-2 font-mono text-eyebrow text-dim transition-colors duration-smooth',
                  'hover:text-ink focus-visible:text-ink',
                )}
              >
                <span className="relative z-10 tracking-[0.22em]">{link.label}</span>
                <span aria-hidden className="pointer-events-none absolute inset-0 rounded-md bg-ice/0 transition-colors duration-smooth group-hover:bg-ice/[0.04]" />
                <span aria-hidden className="pointer-events-none absolute bottom-1.5 left-3.5 right-3.5 h-px origin-center scale-x-0 bg-gradient-to-r from-transparent via-ice/60 to-transparent transition-transform duration-long group-hover:scale-x-100" />
              </Link>
            ))}
          </nav>

          {/* Right cluster */}
          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-1.5 rounded-full border border-border bg-surface-2/60 px-2.5 py-1 sm:flex">
              <LiveDot tone="faithful" size="xs" />
              <span className="font-mono text-[9.5px] uppercase tracking-[0.18em] text-faint">
                v0.1 · live demo
              </span>
            </div>

            <motion.button
              whileHover={{ y: -1 }}
              whileTap={{ scale: 0.97 }}
              transition={{ type: 'spring', stiffness: 320, damping: 22 }}
              className={cn(
                'group relative inline-flex items-center gap-1.5 rounded-lg border border-ice/30 bg-ink px-3.5 py-1.5',
                'font-sans text-caption font-medium text-void',
                'transition-colors duration-smooth hover:bg-ice hover:shadow-glow-ice',
              )}
            >
              <span>Get access</span>
              <ArrowUpRight className="h-3.5 w-3.5 transition-transform duration-smooth group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
            </motion.button>
          </div>
        </div>
      </div>
    </motion.header>
  )
}

export default Nav
