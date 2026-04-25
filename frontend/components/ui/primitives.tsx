'use client'

/**
 * SourceChain UI primitives.
 *
 * One source of truth for the marketing + product surface:
 *   <Section>        canonical vertical rhythm + ambient layers
 *   <SectionHeader>  eyebrow + heading + subcopy triad
 *   <Eyebrow>        mono uppercase micro-label ("· RETRIEVAL")
 *   <LiveDot>        pulsing status dot in a semantic tone
 *   <Pill>           tonal badge (color = meaning)
 *   <Divider>        hairline with optional inset
 *   <Card>           standard glass shell, two elevations
 *   <StatMeta>       dim mono meta line used under stats
 */

import * as React from 'react'
import { motion, type MotionProps } from 'framer-motion'
import { cn } from '@/lib/utils'

/* -------------------------------- tones -------------------------------- */

export type Tone = 'ice' | 'faithful' | 'drift' | 'distorted' | 'critical' | 'plasma' | 'neutral'

const toneText: Record<Tone, string> = {
  ice: 'text-ice',
  faithful: 'text-faithful',
  drift: 'text-drift',
  distorted: 'text-distorted',
  critical: 'text-critical',
  plasma: 'text-plasma',
  neutral: 'text-dim',
}

const toneBorder: Record<Tone, string> = {
  ice: 'border-ice/30',
  faithful: 'border-faithful/30',
  drift: 'border-drift/30',
  distorted: 'border-distorted/30',
  critical: 'border-critical/40',
  plasma: 'border-plasma/30',
  neutral: 'border-border-bright',
}

const toneBg: Record<Tone, string> = {
  ice: 'bg-ice/10',
  faithful: 'bg-faithful/10',
  drift: 'bg-drift/10',
  distorted: 'bg-distorted/10',
  critical: 'bg-critical/10',
  plasma: 'bg-plasma/10',
  neutral: 'bg-surface-2/70',
}

const toneDot: Record<Tone, string> = {
  ice: 'bg-ice shadow-glow-ice',
  faithful: 'bg-faithful shadow-glow-faithful',
  drift: 'bg-drift shadow-glow-drift',
  distorted: 'bg-distorted shadow-glow-distorted',
  critical: 'bg-critical shadow-glow-distorted',
  plasma: 'bg-plasma',
  neutral: 'bg-dim',
}

/* ------------------------------- Section ------------------------------- */

type SectionProps = React.HTMLAttributes<HTMLElement> & {
  /** Vertical rhythm. `md` = py-section, `lg` = py-section-lg, `sm` = py-section-sm. */
  size?: 'sm' | 'md' | 'lg'
  /** Render ambient background layers (grid + mask). */
  ambient?: boolean
  /** Max-width container. Pass `false` to render a raw section with no container. */
  container?: 'prose' | 'narrow' | 'default' | 'wide' | false
}

const containerClass: Record<Exclude<SectionProps['container'], undefined | false>, string> = {
  prose: 'max-w-3xl',
  narrow: 'max-w-5xl',
  default: 'max-w-6xl',
  wide: 'max-w-7xl',
}

export function Section({
  size = 'md',
  ambient = true,
  container = 'wide',
  className,
  children,
  ...rest
}: SectionProps) {
  const padding =
    size === 'lg'
      ? 'py-section md:py-section-lg'
      : size === 'sm'
      ? 'py-section-sm'
      : 'py-section-sm md:py-section'

  return (
    <section
      {...rest}
      className={cn('relative w-full overflow-hidden bg-void', padding, className)}
    >
      {ambient && (
        <>
          <div aria-hidden className="pointer-events-none absolute inset-0 grid-bg mask-radial opacity-40" />
          <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-border-bright to-transparent" />
        </>
      )}
      {container ? (
        <div className={cn('relative mx-auto px-6', containerClass[container])}>{children}</div>
      ) : (
        children
      )}
    </section>
  )
}

/* ------------------------------- Eyebrow ------------------------------- */

type EyebrowProps = {
  tone?: Tone
  children: React.ReactNode
  className?: string
  /** Leading dot adornment style. `leading-dot` = static dot; `pulse` = animated. */
  variant?: 'plain' | 'leading-dot' | 'pulse'
  as?: 'p' | 'span' | 'div'
}

export function Eyebrow({
  tone = 'ice',
  children,
  className,
  variant = 'leading-dot',
  as: Comp = 'p',
}: EyebrowProps) {
  return (
    <Comp
      className={cn(
        'inline-flex items-center gap-2 font-mono uppercase',
        'text-eyebrow',
        toneText[tone],
        className,
      )}
    >
      {variant === 'pulse' ? (
        <LiveDot tone={tone} />
      ) : variant === 'leading-dot' ? (
        <span aria-hidden className="text-faint/70">·</span>
      ) : null}
      <span className="tracking-[0.22em]">{children}</span>
    </Comp>
  )
}

/* -------------------------------- LiveDot ------------------------------- */

export function LiveDot({
  tone = 'ice',
  size = 'sm',
  className,
}: {
  tone?: Tone
  size?: 'xs' | 'sm' | 'md'
  className?: string
}) {
  const dim = size === 'md' ? 'h-2.5 w-2.5' : size === 'xs' ? 'h-1.5 w-1.5' : 'h-2 w-2'
  return (
    <span className={cn('relative inline-flex', dim, className)} aria-hidden>
      <motion.span
        className={cn('absolute inset-0 rounded-full', toneDot[tone], 'opacity-60')}
        animate={{ scale: [1, 1.8, 1], opacity: [0.6, 0, 0.6] }}
        transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
      />
      <span className={cn('relative inline-flex rounded-full', dim, toneDot[tone])} />
    </span>
  )
}

/* --------------------------------- Pill -------------------------------- */

type PillProps = {
  tone?: Tone
  className?: string
  children: React.ReactNode
  icon?: React.ComponentType<{ className?: string }>
  size?: 'sm' | 'md'
}

export function Pill({ tone = 'neutral', className, children, icon: Icon, size = 'sm' }: PillProps) {
  const pad = size === 'md' ? 'px-3 py-1' : 'px-2.5 py-[3px]'
  const font = size === 'md' ? 'text-label' : 'text-eyebrow'
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border font-mono uppercase',
        pad,
        font,
        toneBg[tone],
        toneBorder[tone],
        toneText[tone],
        className,
      )}
    >
      {Icon && <Icon className="h-3 w-3" />}
      <span className="tracking-[0.18em]">{children}</span>
    </span>
  )
}

/* ------------------------------ SectionHeader ------------------------------ */

type SectionHeaderProps = {
  eyebrow?: React.ReactNode
  eyebrowTone?: Tone
  eyebrowVariant?: EyebrowProps['variant']
  title: React.ReactNode
  subtitle?: React.ReactNode
  align?: 'left' | 'center'
  className?: string
  titleSize?: 'md' | 'lg' | 'xl'
}

export function SectionHeader({
  eyebrow,
  eyebrowTone = 'ice',
  eyebrowVariant = 'leading-dot',
  title,
  subtitle,
  align = 'left',
  className,
  titleSize = 'lg',
}: SectionHeaderProps) {
  const titleCls =
    titleSize === 'xl'
      ? 'text-display-xl'
      : titleSize === 'md'
      ? 'text-display-md'
      : 'text-display-lg'

  return (
    <motion.header
      initial={{ opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-80px' }}
      transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
      className={cn(
        'flex flex-col gap-5 max-w-3xl',
        align === 'center' && 'items-center text-center mx-auto',
        className,
      )}
    >
      {eyebrow && (
        <Eyebrow tone={eyebrowTone} variant={eyebrowVariant}>
          {eyebrow}
        </Eyebrow>
      )}
      <h2 className={cn('font-display text-ink', titleCls)}>{title}</h2>
      {subtitle && (
        <p
          className={cn(
            'text-body-lg text-dim max-w-prose-lead leading-relaxed',
            align === 'center' && 'mx-auto',
          )}
        >
          {subtitle}
        </p>
      )}
    </motion.header>
  )
}

/* --------------------------------- Card -------------------------------- */

type CardProps = React.HTMLAttributes<HTMLDivElement> &
  MotionProps & {
    elevation?: 'base' | 'raised'
    accent?: Tone
    padded?: 'sm' | 'md' | 'lg'
  }

export const Card = React.forwardRef<HTMLDivElement, CardProps>(
  ({ elevation = 'base', accent, padded = 'md', className, children, ...rest }, ref) => {
    const pad = padded === 'lg' ? 'p-8 md:p-10' : padded === 'sm' ? 'p-5' : 'p-6 md:p-7'
    return (
      <motion.div
        ref={ref}
        {...rest}
        className={cn(
          'relative rounded-2xl border transition-shadow duration-long',
          elevation === 'raised' ? 'glass-strong shadow-card' : 'glass shadow-card',
          accent ? toneBorder[accent] : 'border-border-bright/70',
          pad,
          'hover:shadow-card-hover',
          className,
        )}
      >
        {children}
      </motion.div>
    )
  },
)
Card.displayName = 'Card'

/* ------------------------------- Divider ------------------------------- */

export function Divider({
  className,
  orientation = 'horizontal',
}: {
  className?: string
  orientation?: 'horizontal' | 'vertical'
}) {
  return (
    <div
      aria-hidden
      className={cn(
        'pointer-events-none',
        orientation === 'horizontal'
          ? 'h-px w-full bg-gradient-to-r from-transparent via-border-bright/80 to-transparent'
          : 'w-px h-full bg-gradient-to-b from-transparent via-border-bright/80 to-transparent',
        className,
      )}
    />
  )
}

/* ------------------------------- StatMeta ------------------------------- */

export function StatMeta({
  label,
  value,
  tone = 'neutral',
  className,
}: {
  label: string
  value: React.ReactNode
  tone?: Tone
  className?: string
}) {
  return (
    <div className={cn('flex flex-col gap-1.5', className)}>
      <span className="font-mono text-eyebrow text-faint">{label}</span>
      <span className={cn('font-mono text-base num tabular-nums', toneText[tone])}>{value}</span>
    </div>
  )
}

/* ----------------------------- Button primitive ----------------------------- */

type ButtonVariant = 'primary' | 'ghost' | 'soft'

type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant
  icon?: React.ComponentType<{ className?: string }>
  iconPosition?: 'start' | 'end'
  size?: 'sm' | 'md' | 'lg'
}

const variantCls: Record<ButtonVariant, string> = {
  primary:
    'bg-ink text-void border-ice/30 hover:bg-ice hover:shadow-glow-ice',
  ghost:
    'bg-surface/70 text-ink border-border-bright hover:bg-surface-2 hover:border-ice/30',
  soft:
    'bg-ice/10 text-ice border-ice/30 hover:bg-ice/15',
}

const sizeCls: Record<NonNullable<ButtonProps['size']>, string> = {
  sm: 'px-3.5 py-1.5 text-caption',
  md: 'px-4 py-2 text-body-sm',
  lg: 'px-5 py-2.5 text-body-sm',
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      variant = 'primary',
      icon: Icon,
      iconPosition = 'end',
      size = 'md',
      className,
      children,
      ...rest
    },
    ref,
  ) => {
    return (
      <button
        ref={ref}
        {...rest}
        className={cn(
          'group inline-flex items-center gap-1.5 rounded-lg border font-sans font-medium',
          'transition-all duration-smooth ease-out-expo',
          'disabled:opacity-50 disabled:pointer-events-none',
          variantCls[variant],
          sizeCls[size],
          className,
        )}
      >
        {Icon && iconPosition === 'start' && <Icon className="h-3.5 w-3.5" />}
        <span>{children}</span>
        {Icon && iconPosition === 'end' && (
          <Icon className="h-3.5 w-3.5 transition-transform duration-smooth group-hover:translate-x-0.5" />
        )}
      </button>
    )
  },
)
Button.displayName = 'Button'
