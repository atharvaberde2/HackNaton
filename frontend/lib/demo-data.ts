export type DistortionLevel = 'faithful' | 'drift' | 'distorted' | 'critical';

export type SourceType =
  | 'primary-study'
  | 'review'
  | 'regulatory'
  | 'news'
  | 'social'
  | 'retraction';

export interface ChainNode {
  id: string;
  year: number;
  source: string;
  sourceType: SourceType;
  title: string;
  originalClaim: string;
  extractedClaim: string;
  distortion: DistortionLevel;
  telephoneScore: number; // 0-100, higher = more distorted
  citations?: number;
  url?: string;
  note?: string;
}

export interface Chain {
  id: string;
  query: string;
  verdict: string;
  nodes: ChainNode[];
}

export const coffeeChain: Chain = {
  id: 'coffee-cancer',
  query: 'Drinking coffee increases your risk of cancer.',
  verdict: 'Outdated — the original classification was reversed in 2016.',
  nodes: [
    {
      id: 'node-1',
      year: 1981,
      source: 'Wertheim et al.',
      sourceType: 'primary-study',
      title: 'Acrylamide formation in heated beverages',
      originalClaim:
        'Acrylamide, formed when coffee is heated to roasting temperatures, is a probable carcinogen in rats at very high oral doses (n=8).',
      extractedClaim:
        'Acrylamide is carcinogenic to rats at very high doses.',
      distortion: 'faithful',
      telephoneScore: 4,
      citations: 312,
      note: 'Sample size: 8 rats. Dose: ~1000× human exposure.',
    },
    {
      id: 'node-2',
      year: 1991,
      source: 'IARC Monograph Vol. 51',
      sourceType: 'regulatory',
      title: 'Coffee, Tea, Mate, Methylxanthines and Methylglyoxal',
      originalClaim:
        'Coffee is classified as Group 2B — possibly carcinogenic to humans. Limited evidence in bladder cancer; inadequate elsewhere.',
      extractedClaim:
        'Coffee is possibly carcinogenic (Group 2B — lowest concern tier).',
      distortion: 'drift',
      telephoneScore: 22,
      citations: 1840,
      note: 'Group 2B also includes aloe vera and pickled vegetables.',
    },
    {
      id: 'node-3',
      year: 2016,
      source: 'CNN Health',
      sourceType: 'news',
      title: '"Coffee linked to bladder cancer, WHO agency says"',
      originalClaim:
        'Coffee has been linked to bladder cancer according to a World Health Organization report.',
      extractedClaim:
        'Coffee causes bladder cancer, per the WHO.',
      distortion: 'distorted',
      telephoneScore: 68,
      citations: 0,
      note: 'No mention of Group 2B tier, dosage, or species.',
    },
    {
      id: 'node-4',
      year: 2017,
      source: 'Facebook / Viral Shares',
      sourceType: 'social',
      title: '"STOP drinking coffee — it causes cancer!"',
      originalClaim:
        'Coffee causes cancer. Stop drinking it immediately. Share to warn your friends.',
      extractedClaim:
        'Coffee causes cancer.',
      distortion: 'critical',
      telephoneScore: 94,
      citations: 0,
      note: 'Shared 2.4M+ times. No source cited.',
    },
    {
      id: 'node-5',
      year: 2016,
      source: 'IARC Update',
      sourceType: 'retraction',
      title: 'IARC removes coffee from Group 2B',
      originalClaim:
        'IARC has re-evaluated the evidence and removed coffee from the list of possibly carcinogenic substances. Evidence did not support classification.',
      extractedClaim:
        'Coffee is NOT classified as carcinogenic. Claim retracted.',
      distortion: 'faithful',
      telephoneScore: 0,
      citations: 620,
      note: 'Chain at node 4 continues spreading despite this reversal.',
    },
  ],
};

export const alternateChains: { id: string; label: string; verdict: string; }[] = [
  {
    id: 'brain-10-percent',
    label: 'We only use 10% of our brain',
    verdict: 'Fabricated — no traceable original source exists',
  },
  {
    id: 'sugar-hyperactivity',
    label: 'Sugar causes hyperactivity in children',
    verdict: 'Debunked — 1995 meta-analysis found no effect',
  },
  {
    id: 'spinach-iron',
    label: 'Spinach has more iron than meat',
    verdict: 'Decimal-point error in 1870 — propagated for 150 years',
  },
  {
    id: 'immigration-crime',
    label: 'Crime increases when immigration increases',
    verdict: 'Cross-domain analysis — see economics literature',
  },
];

export const rotatingPlaceholders: string[] = [
  'Drinking coffee increases your risk of cancer…',
  'We only use 10% of our brain…',
  'Sugar causes hyperactivity in children…',
  'Spinach has more iron than meat…',
  'Crime increases when immigration increases…',
];

export const dataSources = [
  { name: 'Semantic Scholar', count: '214M papers' },
  { name: 'PubMed', count: '36M citations' },
  { name: 'CrossRef', count: '150M records' },
  { name: 'OpenAlex', count: '250M works' },
  { name: 'Retraction Watch', count: '52K retractions' },
  { name: 'arXiv', count: '2.4M preprints' },
];

export const distortionTypes = [
  {
    key: 'amplification',
    label: 'Amplification',
    description:
      'A tentative or qualified finding is restated with certainty and scale it never had.',
    example: '"Correlated with" becomes "causes."',
    color: 'drift',
  },
  {
    key: 'omission',
    label: 'Omission',
    description:
      'Load-bearing caveats — sample size, dosage, species — are stripped as the claim travels.',
    example: 'n=8 rats → "studies show humans…"',
    color: 'drift',
  },
  {
    key: 'inversion',
    label: 'Inversion',
    description:
      'A negative or null finding is reported as a positive one. The sign flips.',
    example: '"No effect observed" → "confirmed effect."',
    color: 'distorted',
  },
  {
    key: 'fabrication',
    label: 'Fabrication',
    description:
      'The claim has no traceable origin. A citation chain dead-ends in vapor.',
    example: '"Scientists say…" (no scientists, no saying)',
    color: 'critical',
  },
] as const;
