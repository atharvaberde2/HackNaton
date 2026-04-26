'use client'

import { useMemo, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { X, Copy, ExternalLink, Check, Mail } from 'lucide-react'
import type { MaterialLine } from '@/lib/plan-types'
import { cn } from '@/lib/utils'

const SUPPLIER_QUICK_ORDER: Record<string, string> = {
  'Sigma-Aldrich': 'https://www.sigmaaldrich.com/US/en/order/quick-order',
  'Thermo Fisher': 'https://www.thermofisher.com/order/catalog/en/US/quickOrder',
  'NEB': 'https://www.neb.com/en-us/quick-order',
  'Promega': 'https://www.promega.com/products/quick-order/',
  'Qiagen': 'https://www.qiagen.com/us/shop/cart/quick-order',
  'IDT': 'https://www.idtdna.com/site/order/oligoentry',
  'Bio-Rad': 'https://www.bio-rad.com/en-us/quick-order',
  'Addgene': 'https://www.addgene.org/cart/',
  'ATCC': 'https://www.atcc.org/cart',
}

function escapeCsvCell(v: string): string {
  if (v.includes(',') || v.includes('"') || v.includes('\n')) {
    return `"${v.replace(/"/g, '""')}"`
  }
  return v
}

function buildCsv(rows: MaterialLine[]): string {
  const header = ['catalog_number', 'name', 'quantity', 'unit_price_usd', 'notes']
  const lines = [header.join(',')]
  for (const r of rows) {
    lines.push([
      r.catalog_number, r.name, r.quantity, r.unit_price_usd.toFixed(2), r.notes || '',
    ].map((v) => escapeCsvCell(String(v ?? ''))).join(','))
  }
  return lines.join('\n')
}

export function OrderListModal({
  open, materials, hypothesis, onClose,
}: {
  open: boolean
  materials: MaterialLine[]
  hypothesis: string
  onClose: () => void
}) {
  const grouped = useMemo(() => {
    const out = new Map<string, MaterialLine[]>()
    for (const m of materials) {
      const key = m.supplier || 'Other'
      if (!out.has(key)) out.set(key, [])
      out.get(key)!.push(m)
    }
    return Array.from(out.entries()).sort((a, b) => b[1].length - a[1].length)
  }, [materials])

  const [copied, setCopied] = useState<string | null>(null)

  const copy = async (supplier: string, csv: string) => {
    try {
      await navigator.clipboard.writeText(csv)
      setCopied(supplier)
      setTimeout(() => setCopied(null), 1200)
    } catch {/* ignore */}
  }

  const mailtoBody = useMemo(() => {
    const lines: string[] = []
    lines.push(`Hypothesis: ${hypothesis}`, '')
    for (const [supplier, rows] of grouped) {
      lines.push(`---- ${supplier} ----`)
      for (const r of rows) {
        lines.push(`${r.catalog_number}  ${r.name}  ${r.quantity}  $${r.unit_price_usd.toFixed(2)}`)
      }
      lines.push('')
    }
    return encodeURIComponent(lines.join('\n'))
  }, [grouped, hypothesis])

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-void/70 backdrop-blur-sm"
          />
          <motion.aside
            initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }}
            transition={{ type: 'spring', stiffness: 280, damping: 32 }}
            className="fixed inset-y-0 right-0 z-50 w-full max-w-2xl overflow-y-auto border-l border-border-bright bg-surface p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="font-mono text-eyebrow uppercase tracking-[0.2em] text-faint">Order list</div>
                <h2 className="mt-1 font-display text-display-sm italic text-ink">
                  {grouped.length} supplier{grouped.length !== 1 && 's'} · {materials.length} line items
                </h2>
                <p className="mt-1 font-sans text-caption text-dim">
                  One CSV per supplier. Copy + paste into the supplier&apos;s Quick Order page — cart fills.
                </p>
              </div>
              <button onClick={onClose} className="rounded-md border border-border bg-surface/60 p-1.5 text-faint transition-colors hover:text-ink">
                <X className="h-4 w-4" />
              </button>
            </div>

            <a
              href={`mailto:?subject=${encodeURIComponent('Procurement list — ' + hypothesis.slice(0, 60))}&body=${mailtoBody}`}
              className="mt-5 inline-flex items-center gap-2 rounded-lg border border-border bg-surface/60 px-3 py-2 font-mono text-caption text-dim transition-colors hover:border-ice/40 hover:text-ice"
            >
              <Mail className="h-3.5 w-3.5" /> Email this list to procurement
            </a>

            <div className="mt-5 space-y-5">
              {grouped.map(([supplier, rows]) => {
                const csv = buildCsv(rows)
                const quickOrderUrl = SUPPLIER_QUICK_ORDER[supplier]
                return (
                  <div key={supplier} className="rounded-xl border border-border bg-surface/40 p-4">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <div className="font-display text-body-lg italic text-ink">{supplier}</div>
                        <div className="font-mono text-label text-faint">
                          {rows.length} line{rows.length !== 1 && 's'} · ${rows.reduce((s, r) => s + r.line_total_usd, 0).toFixed(2)}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => copy(supplier, csv)}
                          className="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-2.5 py-1.5 font-mono text-label text-dim transition-colors hover:border-ice/40 hover:text-ice"
                        >
                          {copied === supplier
                            ? <><Check className="h-3 w-3" /> Copied</>
                            : <><Copy className="h-3 w-3" /> Copy CSV</>}
                        </button>
                        {quickOrderUrl && (
                          <a
                            href={quickOrderUrl} target="_blank" rel="noreferrer"
                            className="inline-flex items-center gap-1.5 rounded-md border border-ice/30 bg-ice/10 px-2.5 py-1.5 font-mono text-label text-ice transition-colors hover:bg-ice/20"
                          >
                            Open {supplier} Quick Order <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                    </div>
                    <pre className="mt-3 max-h-56 overflow-auto rounded-md border border-border/60 bg-void/60 p-3 font-mono text-label text-dim">
                      {csv}
                    </pre>
                  </div>
                )
              })}
              {grouped.length === 0 && (
                <p className="font-sans text-caption text-faint">No materials to order.</p>
              )}
            </div>

            <p className="mt-6 font-sans text-label text-faint">
              No supplier offers a true one-click cart pre-fill, so we do the next-best thing: ready-to-paste CSV per supplier and a deep link to the Quick Order page where you paste it.
            </p>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  )
}
