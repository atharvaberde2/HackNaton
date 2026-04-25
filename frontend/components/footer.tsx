'use client'

import { motion } from 'framer-motion'
import { Github, Twitter, Linkedin } from 'lucide-react'
import Link from 'next/link'

type LinkGroup = {
  heading: string
  links: { label: string; href: string }[]
}

const linkGroups: LinkGroup[] = [
  {
    heading: 'Product',
    links: [
      { label: 'Chain', href: '#chain' },
      { label: 'Distortion', href: '#distortion' },
      { label: 'Sources', href: '#sources' },
      { label: 'API', href: '#api' },
    ],
  },
  {
    heading: 'Company',
    links: [
      { label: 'Manifesto', href: '#manifesto' },
      { label: 'Team', href: '#team' },
      { label: 'Contact', href: '#contact' },
    ],
  },
  {
    heading: 'Resources',
    links: [
      { label: 'Methodology', href: '/methodology' },
      { label: 'Docs', href: '#docs' },
      { label: 'Changelog', href: '#changelog' },
      { label: 'Status', href: '#status' },
    ],
  },
  {
    heading: 'Legal',
    links: [
      { label: 'Privacy', href: '#privacy' },
      { label: 'Terms', href: '#terms' },
    ],
  },
]

const socials = [
  { label: 'GitHub', icon: Github, href: '#github' },
  { label: 'Twitter', icon: Twitter, href: '#twitter' },
  { label: 'LinkedIn', icon: Linkedin, href: '#linkedin' },
]

export function Footer() {
  return (
    <footer className="relative border-t border-border">
      <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-px overflow-hidden">
        <div className="shimmer-line h-px w-full" />
      </div>

      <div className="mx-auto max-w-7xl px-6 py-16">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: '-60px' }}
          transition={{ duration: 0.6 }}
          className="flex flex-col items-start justify-between gap-12 md:flex-row md:gap-16"
        >
          {/* Brand */}
          <div className="max-w-sm">
            <h3 className="font-display text-4xl italic leading-none text-ink">SourceChain</h3>
            <p className="mt-3 font-mono text-label text-faint">
              v0.1 · built in 24 hours · Hack-Nation 2026
            </p>
            <p className="mt-4 text-body-sm leading-relaxed text-dim">We autopsy the internet.</p>
          </div>

          {/* Columns */}
          <nav
            aria-label="Footer"
            className="grid w-full grid-cols-2 gap-10 sm:grid-cols-4 md:w-auto md:gap-14"
          >
            {linkGroups.map((group) => (
              <div key={group.heading} className="flex flex-col gap-4">
                <h4 className="font-mono text-eyebrow text-faint">{group.heading}</h4>
                <ul className="flex flex-col gap-2.5">
                  {group.links.map((link) => (
                    <li key={link.label}>
                      <Link
                        href={link.href}
                        className="text-body-sm text-dim transition-colors duration-smooth hover:text-ink"
                      >
                        {link.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </motion.div>

        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true, margin: '-40px' }}
          transition={{ duration: 0.6, delay: 0.15 }}
          className="mt-14 flex flex-col items-start justify-between gap-5 border-t border-border pt-6 sm:flex-row sm:items-center"
        >
          <p className="font-mono text-caption text-faint">© 2026 SourceChain. All chains reserved.</p>

          <div className="flex items-center gap-5">
            {socials.map(({ label, icon: Icon, href }) => (
              <a
                key={label}
                href={href}
                aria-label={label}
                className="rounded-full p-1.5 text-faint transition-colors duration-smooth hover:text-ice"
              >
                <Icon className="size-[18px]" strokeWidth={1.6} />
              </a>
            ))}
          </div>
        </motion.div>
      </div>
    </footer>
  )
}

export default Footer
