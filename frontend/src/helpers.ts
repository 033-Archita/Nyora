export function treatmentStyle(label: string): { icon: string; className: string } {
  const styles: Record<string, { icon: string; className: string }> = {
    'followed/relied on': { icon: '✓', className: 'followed' },
    approved: { icon: '✓✓', className: 'approved' },
    distinguished: { icon: '⑂', className: 'distinguished' },
    'doubted/not followed': { icon: '?', className: 'doubted' },
    overruled: { icon: '⊘', className: 'overruled' },
    'possibly overruled': { icon: '?', className: 'possibly-overruled' },
    cited: { icon: '', className: 'cited' },
  };
  return styles[label] ?? styles.cited;
}

export function highlightedParts(text: string, offsets: number[][]): Array<{ text: string; highlighted: boolean }> {
  const parts: Array<{ text: string; highlighted: boolean }> = [];
  let cursor = 0;
  for (const [start, end] of [...offsets].sort((a, b) => a[0] - b[0])) {
    if (start < cursor || end > text.length) continue;
    if (start > cursor) parts.push({ text: text.slice(cursor, start), highlighted: false });
    parts.push({ text: text.slice(start, end), highlighted: true });
    cursor = end;
  }
  if (cursor < text.length) parts.push({ text: text.slice(cursor), highlighted: false });
  return parts;
}
