'use client'

import { useEffect, useState, useRef, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Search, ArrowRight, Sparkles, Loader2, AlertCircle } from 'lucide-react'
import { rotatingPlaceholders } from '@/lib/demo-data'
import { cn } from '@/lib/utils'
import { LiveDot } from '@/components/ui/primitives'
import type { AnalyzeResponse } from '@/components/results-view'

const API_URL = 'http://127.0.0.1:8000'

const headlineLine1 = ['We', 'autopsy']
const headlineLine2 = ['the', 'internet.']

const tryChips = [
  { label: 'Coffee & cancer', value: 'Does coffee cause cancer?' },
  { label: '10% brain myth', value: 'We only use 10% of our brain' },
  { label: 'Spinach iron', value: 'Spinach is a top source of iron' },
]

interface HeroProps {
  onResults?: (data: AnalyzeResponse) => void
}

export function Hero({ onResults }: HeroProps) {
  const [query, setQuery] = useState('')
  const [placeholder, setPlaceholder] = useState('')
  const [focused, setFocused] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Typewriter placeholder cycle — pauses when user types.
  useEffect(() => {
    if (query.length > 0) return

    let phraseIndex = 0
    let charIndex = 0
    let deleting = false
    let timeoutId: ReturnType<typeof setTimeout>

    const tick = () => {
      const current = rotatingPlaceholders[phraseIndex % rotatingPlaceholders.length]
      if (!deleting) {
        charIndex++
        setPlaceholder(current.slice(0, charIndex))
        if (charIndex >= current.length) {
          deleting = true
          timeoutId = setTimeout(tick, 2000)
          return
        }
        timeoutId = setTimeout(tick, 52)
      } else {
        charIndex--
        setPlaceholder(current.slice(0, charIndex))
        if (charIndex <= 0) {
          deleting = false
          phraseIndex++
          timeoutId = setTimeout(tick, 500)
          return
        }
        timeoutId = setTimeout(tick, 28)
      }
    }

    timeoutId = setTimeout(tick, 400)
    return () => clearTimeout(timeoutId)
  }, [query])

  const handleSubmit = useCallback(
    async (text: string) => {
      const trimmed = text.trim()
      if (!trimmed || loading) return

      setError(null)
      setLoading(true)

      try {
        const res = await fetch(`${API_URL}/analyze`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text: trimmed }),
        })

        if (!res.ok) {
          const errorBody = await res.text().catch(() => '')
          throw new Error(
            res.status === 422
              ? 'Invalid claim format. Please try a different claim.'
              : res.status >= 500
                ? 'Analysis service is temporarily unavailable. Please try again.'
                : `Request failed (${res.status})${errorBody ? `: ${errorBody}` : ''}`,
          )
        }

        const json = (await res.json()) as AnalyzeResponse
        console.log('[analyze] response:', json)

        if (!json || typeof json !== 'object') {
          throw new Error('Unexpected response from analysis service.')
        }

        onResults?.(json)
      } catch (err) {
        if (err instanceof TypeError && err.message.includes('fetch')) {
          setError('Cannot reach analysis server. Make sure the backend is running at ' + API_URL)
        } else {
          setError(err instanceof Error ? err.message : 'Something went wrong. Please try again.')
        }
      } finally {
        setLoading(false)
      }
    },
    [loading, onResults],
  )

  const handleChip = (value: string) => {
    setQuery(value)
    setTimeout(() => handleSubmit(value), 0)
  }

  return (
    <section className="relative min-h-screen w-full overflow-hidden bg-void">
      {/* Ambient layers */}
      <div aria-hidden className="aurora-bg absolute inset-0" />
      <div aria-hidden className="grid-bg mask-radial absolute inset-0 opacity-60" />
      <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-px shimmer-line opacity-40" />
      <div aria-hidden className="pointer-events-none absolute inset-0 bg-gradient-to-b from-void/0 via-void/0 to-void" />

      <div className="relative z-10 mx-auto flex max-w-6xl flex-col items-center px-6 pb-section pt-36 text-center md:pb-section-lg md:pt-44">
        {/* Eyebrow pill */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.15, ease: [0.22, 1, 0.36, 1] }}
          className="glass inline-flex items-center gap-2 rounded-full border border-border-bright/80 px-3.5 py-1.5"
        >
          <LiveDot tone="faithful" size="xs" />
          <span className="font-mono text-eyebrow text-dim">
            Live <span className="mx-1 text-faint">·</span> Forensic claim provenance
          </span>
        </motion.div>

        {/* Headline */}
        <h1 className="mt-8 font-display text-display-2xl italic leading-[0.92] tracking-tight">
          <span className="flex flex-wrap justify-center gap-x-4 md:gap-x-6">
            {headlineLine1.map((word, i) => {
              const isAutopsy = word === 'autopsy'
              return (
                <motion.span
                  key={`l1-${i}`}
                  initial={{ opacity: 0, y: 40, filter: 'blur(12px)' }}
                  animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
                  transition={{
                    duration: 0.9,
                    delay: 0.3 + i * 0.12,
                    ease: [0.22, 1, 0.36, 1],
                  }}
                  className={cn('relative inline-block', isAutopsy ? 'text-gradient-aurora' : 'text-ink')}
                >
                  {word}
                  {isAutopsy && (
                    <motion.svg
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      transition={{ duration: 0.6, delay: 1.1 }}
                      viewBox="0 0 300 16"
                      preserveAspectRatio="none"
                      aria-hidden
                      className="absolute -bottom-2 left-0 right-0 h-3 w-full overflow-visible"
                    >
                      <motion.path
                        d="M2 8 Q 75 2, 150 7 T 298 6"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        className="text-ice drop-shadow-[0_0_6px_rgba(127,227,255,0.6)]"
                        initial={{ pathLength: 0 }}
                        animate={{ pathLength: 1 }}
                        transition={{ duration: 1.2, delay: 1.1 }}
                      />
                    </motion.svg>
                  )}
                </motion.span>
              )
            })}
          </span>

          <span className="mt-2 flex flex-wrap justify-center gap-x-4 md:gap-x-6">
            {headlineLine2.map((word, i) => (
              <motion.span
                key={`l2-${i}`}
                initial={{ opacity: 0, y: 40, filter: 'blur(12px)' }}
                animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
                transition={{ duration: 0.9, delay: 0.6 + i * 0.12, ease: [0.22, 1, 0.36, 1] }}
                className="inline-block text-gradient-ice"
              >
                {word}
              </motion.span>
            ))}
          </span>
        </h1>

        {/* Subhead */}
        <motion.p
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.9, delay: 1.0, ease: [0.22, 1, 0.36, 1] }}
          className="mt-8 max-w-2xl text-body-lg leading-relaxed text-dim md:text-lead"
        >
          Every claim on the internet has an origin story. Most have been distorted beyond
          recognition. <span className="text-ink/90">SourceChain</span> rebuilds the citation
          chain, measures how much meaning mutated, and shows you exactly where the telephone
          game broke down.
        </motion.p>

        {/* Search */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 1.2, ease: [0.22, 1, 0.36, 1] }}
          className="mt-12 w-full max-w-3xl"
        >
          <div
            className={cn(
              'group relative rounded-2xl transition-shadow duration-long',
              focused && 'shadow-glow-ice',
            )}
          >
            {/* Focus halo */}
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
                'relative rounded-2xl border transition-colors duration-long',
                'glass-strong',
                focused ? 'border-ice/50 bg-surface-2/90' : 'border-border-bright bg-surface/80',
              )}
            >
              <label className="flex items-center gap-3 px-4 py-3.5 md:px-5">
                <span className="sr-only">Claim</span>
                <span className="relative shrink-0">
                  <span
                    aria-hidden
                    className={cn(
                      'absolute inset-0 blur-md transition-opacity duration-long',
                      focused ? 'bg-ice/60 opacity-100' : 'opacity-0',
                    )}
                  />
                  <Search
                    className={cn(
                      'relative h-4 w-4 transition-colors duration-smooth',
                      focused ? 'text-ice' : 'text-faint',
                    )}
                    strokeWidth={2}
                  />
                </span>

                <span className="hidden border-r border-border pr-3 font-mono text-eyebrow text-faint sm:inline-block">
                  claim
                </span>

                <input
                  ref={inputRef}
                  type="text"
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value)
                    if (error) setError(null)
                  }}
                  onFocus={() => setFocused(true)}
                  onBlur={() => setFocused(false)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault()
                      handleSubmit(query)
                    }
                  }}
                  disabled={loading}
                  placeholder={placeholder || 'Paste a claim, URL, or headline…'}
                  className={cn(
                    'min-w-0 flex-1 bg-transparent text-body text-ink outline-none',
                    'placeholder:text-faint/80',
                    'caret-ice',
                    loading && 'opacity-60',
                  )}
                  aria-label="Claim to trace"
                />

                <motion.button
                  whileHover={loading ? undefined : { y: -1 }}
                  whileTap={loading ? undefined : { scale: 0.96 }}
                  transition={{ type: 'spring', stiffness: 320, damping: 22 }}
                  onClick={() => handleSubmit(query)}
                  disabled={loading || !query.trim()}
                  className={cn(
                    'group/btn inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-ice/30 px-4 py-2',
                    'bg-ink font-sans text-caption font-medium text-void',
                    'transition-all duration-smooth',
                    loading
                      ? 'cursor-wait opacity-80'
                      : !query.trim()
                        ? 'cursor-not-allowed opacity-50'
                        : 'hover:bg-ice hover:shadow-glow-ice',
                  )}
                >
                  {loading ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" strokeWidth={2.25} />
                      <span className="hidden sm:inline">Tracing…</span>
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-3.5 w-3.5 opacity-80 group-hover/btn:opacity-100" strokeWidth={2.25} />
                      <span className="hidden sm:inline">Trace chain</span>
                      <ArrowRight className="h-3.5 w-3.5 transition-transform duration-smooth group-hover/btn:translate-x-0.5" />
                    </>
                  )}
                </motion.button>
              </label>
            </div>
          </div>

          {/* Error */}
          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="mt-3 flex items-start gap-2 rounded-xl border border-distorted/30 bg-distorted/10 px-4 py-2.5"
                role="alert"
              >
                <AlertCircle className="mt-px h-4 w-4 shrink-0 text-distorted" />
                <span className="font-sans text-caption text-distorted">{error}</span>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Try chips */}
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: 1.45 }}
            className="mt-4 flex flex-wrap items-center justify-center gap-2"
          >
            <span className="mr-1 font-mono text-eyebrow text-faint">Try</span>
            {tryChips.map((chip) => (
              <button
                key={chip.label}
                type="button"
                onClick={() => handleChip(chip.value)}
                disabled={loading}
                className={cn(
                  'group rounded-full border border-border bg-surface/70 px-3 py-1.5',
                  'transition-all duration-smooth',
                  'hover:border-border-bright hover:bg-surface-2',
                  loading && 'cursor-not-allowed opacity-50',
                )}
              >
                <span className="font-sans text-caption text-dim transition-colors group-hover:text-ink">
                  {chip.label}
                </span>
              </button>
            ))}
          </motion.div>
        </motion.div>

        {/* Trust row */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 1.7 }}
          className="mt-14 flex flex-wrap items-center justify-center gap-x-3 gap-y-2 font-mono text-label text-faint"
        >
          <span className="uppercase tracking-[0.18em]">Traces</span>
          <span className="text-dim">214M papers</span>
          <span className="text-faint/60">·</span>
          <span className="text-dim">36M citations</span>
          <span className="text-faint/60">·</span>
          <span className="text-dim">52K retractions</span>
          <span className="text-faint/60">·</span>
          <span className="text-faithful">99.2% faithful</span>
        </motion.div>
      </div>

      {/* Bottom fade */}
      <div aria-hidden className="pointer-events-none absolute inset-x-0 bottom-0 h-40 bg-gradient-to-b from-transparent to-void" />
    </section>
  )
}

export default Hero
