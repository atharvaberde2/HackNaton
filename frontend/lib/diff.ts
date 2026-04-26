// Tiny word-level LCS diff for highlighting changes between Plan A and Plan B
// in the demo learning-loop screen. No external deps.

export type DiffOp = 'equal' | 'add' | 'remove'
export interface DiffToken { op: DiffOp; text: string }

function tokenize(s: string): string[] {
  // Split into words AND keep separators so output reads naturally.
  return s.split(/(\s+)/).filter((t) => t.length > 0)
}

export function diffWords(a: string, b: string): DiffToken[] {
  const A = tokenize(a)
  const B = tokenize(b)
  const n = A.length
  const m = B.length
  // LCS table
  const dp: number[][] = Array.from({ length: n + 1 }, () => Array(m + 1).fill(0))
  for (let i = 1; i <= n; i++) {
    for (let j = 1; j <= m; j++) {
      if (A[i - 1] === B[j - 1]) dp[i][j] = dp[i - 1][j - 1] + 1
      else dp[i][j] = Math.max(dp[i - 1][j], dp[i][j - 1])
    }
  }
  // Walk back
  const out: DiffToken[] = []
  let i = n, j = m
  while (i > 0 && j > 0) {
    if (A[i - 1] === B[j - 1]) {
      out.push({ op: 'equal', text: A[i - 1] })
      i--; j--
    } else if (dp[i - 1][j] >= dp[i][j - 1]) {
      out.push({ op: 'remove', text: A[i - 1] })
      i--
    } else {
      out.push({ op: 'add', text: B[j - 1] })
      j--
    }
  }
  while (i > 0) { out.push({ op: 'remove', text: A[i - 1] }); i-- }
  while (j > 0) { out.push({ op: 'add', text: B[j - 1] }); j-- }
  return out.reverse()
}
