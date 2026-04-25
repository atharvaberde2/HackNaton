'use client'

import Link from 'next/link'
import { motion, type Variants } from 'framer-motion'
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  Database,
  Brain,
  Scale,
  AlertTriangle,
  FileText,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Eyebrow } from '@/components/ui/primitives'

/* ------------------------------------------------------------------ */
/*  These constants are the single source of truth for the numbers    */
/*  shown on this page. Regenerate from backend/reports/fever_eval.json */
/*  after every calibration refit.                                     */
/* ------------------------------------------------------------------ */
const EVAL = {
  dataset: 'FEVER labelled_dev (SUPPORTED + REFUTED only)',
  nTotal: 332,
  nTrain: 222,
  nTest: 110,
  perClass: 166,
  seed: 0,
  labelAccuracy: 0.700,
  ece: 0.052,
  macroF1: 0.689,
  meanAccuracy20Seeds: 0.700,
  accuracyStd: 0.021,
  accuracyMin: 0.645,
  accuracyMax: 0.736,
  classes: ['SUPPORTED', 'REFUTED'] as const,
  classMetrics: {
    SUPPORTED: { precision: 0.82, recall: 0.51, f1: 0.63 },
    REFUTED:   { precision: 0.64, recall: 0.89, f1: 0.75 },
  },
  confusionMatrix: [
    [28, 27],
    [6, 49],
  ],
  lastUpdated: '2026-04-15',
}

const COLORS = {
  SUPPORTED: '#22E2A5',
  REFUTED: '#FF4B5C',
}

const LABEL_ICONS = {
  SUPPORTED: CheckCircle2,
  REFUTED: XCircle,
}

const EASE = [0.22, 1, 0.36, 1] as const

/* ----------------------------- variants ----------------------------- */

const fadeUp: Variants = {
  hidden: { opacity: 0, y: 18 },
  show: { opacity: 1, y: 0, transition: { duration: 0.6, ease: EASE } },
}

const fadeRight: Variants = {
  hidden: { opacity: 0, x: -12 },
  show: { opacity: 1, x: 0, transition: { duration: 0.5, ease: EASE } },
}

const container: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08, delayChildren: 0.08 } },
}

const sectionHeading: Variants = {
  hidden: { opacity: 0, y: 10 },
  show: { opacity: 1, y: 0, transition: { duration: 0.5, ease: EASE } },
}

/* ----------------------------- components ----------------------------- */

function MetricCard({
  label,
  value,
  hint,
  tone = 'neutral',
}: {
  label: string
  value: string
  hint?: string
  tone?: 'good' | 'warn' | 'neutral'
}) {
  const toneStyles = {
    good: { border: 'border-faithful/30', glow: '0 0 60px rgba(34,226,165,0.10)', text: 'text-faithful' },
    warn: { border: 'border-drift/30', glow: '0 0 60px rgba(245,181,68,0.10)', text: 'text-drift' },
    neutral: { border: 'border-border-bright', glow: 'none', text: 'text-ink' },
  }[tone]

  return (
    <motion.div
      variants={fadeUp}
      whileHover={{ y: -4, transition: { duration: 0.3, ease: EASE } }}
      className={cn('glass group relative overflow-hidden rounded-2xl border p-6', toneStyles.border)}
      style={{ boxShadow: toneStyles.glow }}
    >
      <span
        aria-hidden
        className="pointer-events-none absolute inset-x-0 top-0 h-px overflow-hidden"
      >
        <span className="shimmer-line absolute inset-0 opacity-0 transition-opacity duration-long group-hover:opacity-100" />
      </span>

      <Eyebrow tone="neutral" variant="plain" className="mb-3">{label}</Eyebrow>
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        whileInView={{ opacity: 1, scale: 1 }}
        viewport={{ once: true }}
        transition={{ duration: 0.7, ease: EASE, delay: 0.25 }}
        className={cn('font-display text-4xl italic leading-none num', toneStyles.text)}
      >
        {value}
      </motion.div>
      {hint && (
        <div className="mt-3 font-mono text-label leading-relaxed text-faint">
          {hint}
        </div>
      )}
    </motion.div>
  )
}

function ConfusionMatrix() {
  const classes = EVAL.classes
  const matrix = EVAL.confusionMatrix
  const maxVal = Math.max(...matrix.flat())

  return (
    <motion.div
      variants={fadeUp}
      className="glass rounded-2xl border border-border-bright p-6 md:p-8"
    >
      <Eyebrow tone="neutral" variant="plain" className="mb-5">
        confusion matrix · rows=gold · cols=predicted · n={EVAL.nTest}
      </Eyebrow>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr>
              <th className="p-2 text-left font-mono text-eyebrow text-faint"></th>
              {classes.map((c) => (
                <th
                  key={c}
                  className="min-w-[80px] p-2 text-center font-mono text-eyebrow tracking-[0.22em]"
                  style={{ color: COLORS[c] }}
                >
                  pred {c.slice(0, 3)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, i) => (
              <tr key={i}>
                <td
                  className="p-2 text-right font-mono text-eyebrow tracking-[0.22em]"
                  style={{ color: COLORS[classes[i]] }}
                >
                  gold {classes[i].slice(0, 3)}
                </td>
                {row.map((val, j) => {
                  const intensity = maxVal > 0 ? val / maxVal : 0
                  const isDiagonal = i === j
                  const baseHex = COLORS[classes[i]]
                  const delay = (i * row.length + j) * 0.08
                  return (
                    <td key={j} className="p-0">
                      <motion.div
                        initial={{ opacity: 0, scale: 0.8 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        viewport={{ once: true, margin: '-40px' }}
                        transition={{ duration: 0.5, ease: EASE, delay }}
                        className={cn(
                          'm-1 flex h-14 items-center justify-center rounded-lg border font-mono text-xl num',
                          isDiagonal ? 'border-ice/40' : 'border-border'
                        )}
                        style={{
                          backgroundColor: isDiagonal
                            ? `${baseHex}${Math.round(intensity * 40 + 8).toString(16).padStart(2, '0')}`
                            : `rgba(255,255,255,${intensity * 0.08 + 0.02})`,
                          color: isDiagonal ? baseHex : 'rgba(255,255,255,0.7)',
                        }}
                      >
                        {val}
                      </motion.div>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </motion.div>
  )
}

function PerClassTable() {
  return (
    <motion.div
      variants={fadeUp}
      className="glass rounded-2xl border border-border-bright p-6 md:p-8"
    >
      <Eyebrow tone="neutral" variant="plain" className="mb-5">per-class metrics</Eyebrow>
      <motion.div
        variants={container}
        initial="hidden"
        whileInView="show"
        viewport={{ once: true, margin: '-60px' }}
        className="space-y-3"
      >
        {EVAL.classes.map((c) => {
          const m = EVAL.classMetrics[c]
          const Icon = LABEL_ICONS[c]
          return (
            <motion.div
              key={c}
              variants={fadeRight}
              whileHover={{ x: 3, transition: { duration: 0.3, ease: EASE } }}
              className="flex flex-col gap-2 rounded-xl border border-border bg-surface-2/50 p-4 md:flex-row md:items-center"
            >
              <div className="flex items-center gap-3 md:w-56">
                <motion.div
                  whileHover={{ rotate: 4, scale: 1.05 }}
                  transition={{ type: 'spring', stiffness: 280, damping: 18 }}
                  className="flex h-9 w-9 items-center justify-center rounded-lg border"
                  style={{ borderColor: `${COLORS[c]}66`, backgroundColor: `${COLORS[c]}11` }}
                >
                  <Icon className="h-4 w-4" style={{ color: COLORS[c] }} />
                </motion.div>
                <div className="font-mono text-label uppercase tracking-[0.22em]" style={{ color: COLORS[c] }}>
                  {c}
                </div>
              </div>
              <div className="flex flex-1 gap-6">
                {(['precision', 'recall', 'f1'] as const).map((k, ki) => (
                  <motion.div
                    key={k}
                    initial={{ opacity: 0, y: 6 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.4, ease: EASE, delay: 0.15 + ki * 0.07 }}
                    className="flex flex-col gap-1"
                  >
                    <span className="font-mono text-eyebrow text-faint">{k}</span>
                    <span className="font-mono text-base text-ink num">{m[k].toFixed(2)}</span>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          )
        })}
      </motion.div>
    </motion.div>
  )
}

function PipelineStep({
  icon: Icon,
  step,
  title,
  body,
  index,
}: {
  icon: typeof Database
  step: string
  title: string
  body: string
  index: number
}) {
  return (
    <motion.div
      variants={fadeUp}
      whileHover={{ y: -3, transition: { duration: 0.3, ease: EASE } }}
      className="group glass relative overflow-hidden rounded-2xl border border-border-bright p-5"
    >
      <span
        aria-hidden
        className="pointer-events-none absolute left-0 top-5 h-10 w-[2px] origin-top scale-y-0 bg-gradient-to-b from-ice/80 to-transparent transition-transform duration-long ease-out-expo group-hover:scale-y-100"
      />
      <div className="flex items-start gap-4">
        <motion.div
          initial={{ opacity: 0, scale: 0.8, rotate: -6 }}
          whileInView={{ opacity: 1, scale: 1, rotate: 0 }}
          viewport={{ once: true, margin: '-40px' }}
          transition={{ duration: 0.55, ease: EASE, delay: 0.05 + index * 0.05 }}
          whileHover={{ rotate: 4, scale: 1.06 }}
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-ice/30 bg-ice/10"
        >
          <Icon className="h-5 w-5 text-ice" />
        </motion.div>
        <div className="flex-1">
          <Eyebrow tone="neutral" variant="plain" className="mb-1.5">{step}</Eyebrow>
          <div className="mb-1 font-display text-lg italic text-ink">{title}</div>
          <p className="text-body-sm leading-relaxed text-dim">{body}</p>
        </div>
      </div>
    </motion.div>
  )
}

/* ------------------------------- page ------------------------------- */

const HEADING_WORDS = ['How', 'we', 'measured', 'this.'] as const

export default function MethodologyPage() {
  return (
    <main className="relative min-h-screen w-full overflow-x-hidden bg-void text-ink">
      <div className="absolute inset-0 aurora-bg" />
      <div className="absolute inset-0 grid-bg mask-radial opacity-60" />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-void/0 via-void/0 to-void" />

      <div className="relative z-10 mx-auto max-w-6xl px-6 pt-28 pb-24 md:pt-36">
        {/* Back link */}
        <motion.div
          initial={{ opacity: 0, x: -8 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, ease: EASE }}
          className="mb-10 inline-block"
        >
          <Link
            href="/"
            className={cn(
              'group inline-flex items-center gap-2 rounded-xl border border-border-bright bg-surface/80 px-4 py-2',
              'font-mono text-label uppercase tracking-[0.18em] text-dim',
              'transition-colors duration-smooth hover:border-ice/30 hover:bg-surface-2 hover:text-ink',
            )}
          >
            <ArrowLeft className="h-3.5 w-3.5 transition-transform duration-smooth group-hover:-translate-x-0.5" />
            back to home
          </Link>
        </motion.div>

        {/* Hero */}
        <motion.div
          initial="hidden"
          animate="show"
          variants={container}
          className="mb-20"
        >
          <motion.div variants={fadeUp} className="mb-5">
            <Eyebrow tone="ice" variant="leading-dot">evaluation report</Eyebrow>
          </motion.div>
          <h1 className="font-display text-display-xl italic leading-tight text-ink">
            {HEADING_WORDS.map((word, i) => {
              const isAccent = word === 'measured'
              return (
                <motion.span
                  key={i}
                  initial={{ opacity: 0, y: 24 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.7, ease: EASE, delay: 0.2 + i * 0.08 }}
                  className={cn(
                    'inline-block',
                    isAccent && 'text-gradient-aurora',
                    i < HEADING_WORDS.length - 1 && 'mr-[0.25em]',
                  )}
                >
                  {isAccent ? (
                    <motion.span
                      animate={{
                        textShadow: [
                          '0 0 30px rgba(127,227,255,0.12)',
                          '0 0 60px rgba(127,227,255,0.32)',
                          '0 0 30px rgba(127,227,255,0.12)',
                        ],
                      }}
                      transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut', delay: 1 }}
                    >
                      {word}
                    </motion.span>
                  ) : (
                    word
                  )}
                </motion.span>
              )
            })}
          </h1>
          <motion.p
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: EASE, delay: 0.7 }}
            className="mt-6 max-w-prose-lead text-body-lg leading-relaxed text-dim"
          >
            Tested on {EVAL.nTotal} stratified {EVAL.dataset} claims ({EVAL.perClass} per class),
            split {EVAL.nTrain}/{EVAL.nTest} train/test with seed {EVAL.seed}. SourceChain commits
            to a binary verdict on every claim &mdash; we never hide behind &ldquo;not enough info.&rdquo;
            We publish our error rate; most fact-checkers don&apos;t.
          </motion.p>
        </motion.div>

        {/* Headline metrics */}
        <motion.section
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          variants={container}
          className="mb-16"
        >
          <motion.div variants={sectionHeading} className="mb-5">
            <Eyebrow tone="ice" variant="leading-dot">headline metrics</Eyebrow>
          </motion.div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <MetricCard
              label="label accuracy (20-seed mean)"
              value={`${(EVAL.meanAccuracy20Seeds * 100).toFixed(1)}%`}
              hint={`Cross-validated across 20 random 67/33 splits. σ=${(EVAL.accuracyStd * 100).toFixed(1)}pp, range ${(EVAL.accuracyMin * 100).toFixed(0)}–${(EVAL.accuracyMax * 100).toFixed(0)}%. Binary baseline = 50%.`}
              tone="good"
            />
            <MetricCard
              label="expected calibration error"
              value={EVAL.ece.toFixed(3)}
              hint="Lower is better. Measures how well displayed confidence matches empirical accuracy across bins (seed=42 reference split)."
              tone="good"
            />
            <MetricCard
              label="macro f1"
              value={EVAL.macroF1.toFixed(2)}
              hint="Unweighted mean of per-class F1 across SUPPORTED and REFUTED."
              tone="neutral"
            />
          </div>
        </motion.section>

        {/* Reliability diagram */}
        <motion.section
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          variants={container}
          className="mb-16"
        >
          <motion.div variants={sectionHeading} className="mb-5">
            <Eyebrow tone="ice" variant="leading-dot">reliability diagram</Eyebrow>
          </motion.div>
          <motion.div
            variants={fadeUp}
            className="glass-strong rounded-2xl border border-border-bright p-6 md:p-8"
          >
            <div className="grid grid-cols-1 gap-8 md:grid-cols-2 md:items-center">
              <motion.div
                initial={{ opacity: 0, scale: 0.96 }}
                whileInView={{ opacity: 1, scale: 1 }}
                viewport={{ once: true, margin: '-60px' }}
                transition={{ duration: 0.8, ease: EASE, delay: 0.1 }}
                whileHover={{ scale: 1.01 }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src="/reliability.png"
                  alt="Reliability diagram: calibration bars versus perfect calibration line"
                  className="w-full rounded-xl border border-border-bright bg-white"
                />
              </motion.div>
              <motion.div
                variants={container}
                initial="hidden"
                whileInView="show"
                viewport={{ once: true, margin: '-60px' }}
                className="space-y-4 text-body-sm leading-relaxed text-dim md:text-body"
              >
                <motion.p variants={fadeUp}>
                  A reliability diagram plots the model&apos;s stated confidence against its
                  actual accuracy. A perfectly calibrated model traces the diagonal.
                </motion.p>
                <motion.p variants={fadeUp}>
                  The <span className="text-faithful">bars</span> show accuracy per confidence
                  bin. The <span className="text-distorted">gaps</span> above show where the
                  model is overconfident.
                </motion.p>
                <motion.p variants={fadeUp}>
                  ECE is the mass-weighted mean of those gaps. We report it alongside every
                  verdict so users can weight our output against their own priors.
                </motion.p>
              </motion.div>
            </div>
          </motion.div>
        </motion.section>

        {/* Per-class + confusion matrix */}
        <motion.section
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          variants={container}
          className="mb-16"
        >
          <motion.div variants={sectionHeading} className="mb-5">
            <Eyebrow tone="ice" variant="leading-dot">class breakdown</Eyebrow>
          </motion.div>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <PerClassTable />
            <ConfusionMatrix />
          </div>
        </motion.section>

        {/* Pipeline */}
        <motion.section
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          variants={container}
          className="mb-16"
        >
          <motion.div variants={sectionHeading} className="mb-5">
            <Eyebrow tone="ice" variant="leading-dot">pipeline under test</Eyebrow>
          </motion.div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <PipelineStep
              index={0}
              icon={Database}
              step="step 1 · retrieval"
              title="Multi-source search"
              body="Tavily web + Wikipedia MediaWiki API + 6 academic APIs (Semantic Scholar, PubMed, CrossRef, OpenAlex, arXiv, Retraction Watch) in parallel. Wikipedia is the FEVER gold corpus and is weighted accordingly."
            />
            <PipelineStep
              index={1}
              icon={FileText}
              step="step 2 · relevance + clean"
              title="Filter and sentence-split"
              body="Drop off-topic sources with an OpenAI embedding-based relevance gate. Boilerplate stripping and dedup by domain. Cap at top-8 by (0.55·relevance + 0.35·authority + 0.10·raw_score) — empirically optimal vs cap=20."
            />
            <PipelineStep
              index={2}
              icon={Brain}
              step="step 3 · sentence-level NLI"
              title="DeBERTa-v3 natural language inference"
              body="Frozen cross-encoder/nli-deberta-v3-base runs on every (source sentence, claim) pair in one batched call. Topicality gate blocks unrelated sentences from setting stance."
            />
            <PipelineStep
              index={3}
              icon={Scale}
              step="step 4 · calibrated binary verdict"
              title="Authority-weighted softmax + binary logistic regression"
              body="Per-source NLI softmaxes are authority-weighted and fed into a binary logistic regression fitted on FEVER train. Output is always SUPPORTED or REFUTED — no hedge class."
            />
          </div>
        </motion.section>

        {/* Honesty section */}
        <motion.section
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          variants={container}
          className="mb-16"
        >
          <motion.div variants={sectionHeading} className="mb-5">
            <Eyebrow tone="drift" variant="leading-dot">what this is not</Eyebrow>
          </motion.div>
          <motion.div
            variants={fadeUp}
            className="glass rounded-2xl border border-drift/30 p-6 md:p-8"
          >
            <div className="mb-5 flex items-start gap-4">
              <motion.div
                initial={{ opacity: 0, scale: 0.7, rotate: -8 }}
                whileInView={{ opacity: 1, scale: 1, rotate: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.6, ease: EASE, delay: 0.15 }}
                whileHover={{ rotate: [-4, 4, -2, 0], transition: { duration: 0.5 } }}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-drift/40 bg-drift/10"
              >
                <AlertTriangle className="h-5 w-5 text-drift" />
              </motion.div>
              <div>
                <motion.div
                  initial={{ opacity: 0, y: 8 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.5, ease: EASE, delay: 0.2 }}
                  className="font-display text-xl italic text-drift"
                >
                  Not a truth oracle.
                </motion.div>
                <motion.p
                  initial={{ opacity: 0, y: 8 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.5, ease: EASE, delay: 0.28 }}
                  className="mt-2 text-body-sm leading-relaxed text-dim md:text-body"
                >
                  SourceChain produces a <em>calibrated opinion</em> from retrieved text. It is
                  not a substitute for domain experts, peer-reviewed sources, or your own
                  judgment — especially on medical, legal, or political claims.
                </motion.p>
              </div>
            </div>
            <motion.ul
              variants={container}
              initial="hidden"
              whileInView="show"
              viewport={{ once: true, margin: '-40px' }}
              className="ml-14 space-y-2 text-body-sm leading-relaxed text-dim"
            >
              {[
                <>
                  Evaluated against <span className="text-ink">label</span> correctness only; we
                  do not compute the true FEVER score (label conditioned on gold evidence
                  retrieval).
                </>,
                <>
                  FEVER&apos;s <span className="text-ink">NOT_ENOUGH_INFO</span> bucket is
                  excluded from calibration and reported accuracy. SourceChain is a binary
                  classifier — on claims with genuinely no retrievable evidence it still commits
                  to a side.
                </>,
                <>
                  Retrieval quality bounds accuracy: claims requiring sources not indexed by
                  Tavily, Wikipedia, or our academic APIs will fall back to whichever side the
                  weakest available evidence leans.
                </>,
                <>
                  Sentence-level NLI is known to be brittle on numeric, quantitative, and
                  temporal claims. We flag low-confidence outputs rather than hiding them.
                </>,
                <>
                  Source authority is a <span className="text-ink">weight</span> on the
                  probability distribution, not a truth signal. A high-authority source saying
                  the wrong thing still counts as saying the wrong thing.
                </>,
                <>
                  We cap at <span className="text-ink">8 sources</span>, not 20. Empirically, a
                  20-source cap drops mean accuracy ~10pts (to 67.4%) because lower-ranked
                  extras dilute the authority-weighted softmax. Eight high-quality sources beat
                  twenty mediocre ones.
                </>,
              ].map((content, i) => (
                <motion.li key={i} variants={fadeRight}>
                  <span className="text-faint">·</span> {content}
                </motion.li>
              ))}
            </motion.ul>
          </motion.div>
        </motion.section>

        {/* How to reproduce */}
        <motion.section
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          variants={container}
          className="mb-16"
        >
          <motion.div variants={sectionHeading} className="mb-5">
            <Eyebrow tone="ice" variant="leading-dot">reproduce this evaluation</Eyebrow>
          </motion.div>
          <motion.div
            variants={fadeUp}
            className="glass rounded-2xl border border-border-bright p-6 md:p-8"
          >
            <motion.div
              variants={container}
              initial="hidden"
              whileInView="show"
              viewport={{ once: true, margin: '-40px' }}
              className="font-mono text-caption leading-relaxed text-dim"
            >
              {[
                { tone: 'faint', text: '# 1. collect per-claim NLI features on stratified FEVER' },
                { tone: 'ink', text: `.venv/Scripts/python.exe scripts/eval_fever.py --n ${EVAL.nTotal} --seed ${EVAL.seed}`, gap: true },
                { tone: 'faint', text: '# 2. fit logistic-regression calibration + compute ECE' },
                { tone: 'ink', text: '.venv/Scripts/python.exe scripts/fit_calibration.py', gap: true },
                { tone: 'faint', text: '# 3. artifacts written' },
                { tone: 'ink', text: 'reports/calibration.json · reports/fever_eval.json · reports/reliability.png' },
              ].map((line, i) => (
                <motion.div
                  key={i}
                  variants={fadeRight}
                  className={cn(
                    line.tone === 'faint' ? 'text-faint' : 'text-ink',
                    line.gap ? 'mb-4' : 'mb-2',
                  )}
                >
                  {line.text}
                </motion.div>
              ))}
            </motion.div>
          </motion.div>
        </motion.section>

        {/* Footer strip */}
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true, margin: '-40px' }}
          transition={{ duration: 0.8, ease: EASE }}
          className="border-t border-border/60 pt-8 text-center font-mono text-eyebrow text-faint"
        >
          last updated {EVAL.lastUpdated} · dataset {EVAL.dataset} · n={EVAL.nTotal}
        </motion.div>
      </div>
    </main>
  )
}
