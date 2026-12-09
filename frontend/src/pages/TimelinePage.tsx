import { useEffect, useMemo, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useApi, type Card } from '../api';

type Edge = { citing_pk: string; cited_pk: string; label: string; evidence: string; source: string };
type TimelineData = { nodes: Card[]; edges: Edge[]; truncated: boolean; note: string };
type Point = Card & { x: number; y: number; fx?: number; targetY: number; radius: number };
const labels = ['cited', 'followed/relied on', 'approved', 'distinguished', 'doubted/not followed', 'overruled', 'possibly overruled'];
const colors: Record<string, string> = { cited: '#7A5648', 'followed/relied on': '#5E6A3A', approved: '#2F6B66', distinguished: '#7F5614', 'doubted/not followed': '#9C3F55', overruled: '#9C3F55', 'possibly overruled': '#9C3F55' };
const dashes: Record<string, string> = { cited: '', 'followed/relied on': '', approved: '3 2', distinguished: '8 3', 'doubted/not followed': '2 3', overruled: '10 3', 'possibly overruled': '2 4' };
const chart = { left: 310, anchorX: 150, right: 1160, top: 52, bottom: 596 };

function timelineX(year: number, minimum: number, maximum: number) {
  if (minimum === maximum) return (chart.left + chart.right) / 2;
  return chart.left + ((year - minimum) / (maximum - minimum)) * (chart.right - chart.left);
}

function yearTicks(minimum: number, maximum: number) {
  const roughStep = Math.max((maximum - minimum) / 6, 1);
  const magnitude = 10 ** Math.floor(Math.log10(roughStep));
  const step = Math.max(1, Math.ceil(roughStep / magnitude) * magnitude);
  const ticks: number[] = [];
  for (let year = Math.ceil(minimum / step) * step; year <= maximum; year += step) ticks.push(year);
  return ticks;
}

export default function TimelinePage() {
  const location = useLocation();
  const query = new URLSearchParams(location.search);
  const caseId = query.get('case');
  const topic = query.get('topic') || query.get('subtopic');
  const [listView, setListView] = useState(false);
  const [more, setMore] = useState(40);
  const [selected, setSelected] = useState<Card | Edge | null>(null);
  const [visible, setVisible] = useState<string[]>(labels);
  const [points, setPoints] = useState<Point[]>([]);
  const request = useApi<TimelineData>(`/api/timeline?${caseId ? `case=${encodeURIComponent(caseId)}&max_nodes=${more}` : `topic=${encodeURIComponent(topic || '')}&top=${more}`}`);
  const meta = useApi<any>('/api/meta');
  const nodes = request.data?.nodes || [];
  const visibleEdges = useMemo(() => (request.data?.edges || []).filter(edge => visible.includes(edge.label)), [request.data, visible]);
  // The numeric axis describes the core collection only; anchors sit in a separate older-cases rail.
  const coreYears = nodes.filter(node => node.tier === 'core').map(node => node.decision_year || 0);
  const minimum = meta.data?.years?.core?.min ?? Math.min(...coreYears, 0);
  const maximum = meta.data?.years?.core?.max ?? Math.max(...coreYears, 1);
  const ticks = [...new Set([minimum, ...yearTicks(minimum, maximum), maximum])].sort((a, b) => a - b);
  const pointById = new Map(points.map(point => [point.case_pk, point]));
  const selectedIsEdge = selected !== null && 'evidence' in selected;
  const selectedCase = selected && !selectedIsEdge ? selected as Point : null;
  const selectedCitingCase = selectedIsEdge ? pointById.get((selected as Edge).citing_pk) : null;
  const selectedCitedCase = selectedIsEdge ? pointById.get((selected as Edge).cited_pk) : null;

  useEffect(() => {
    let cancelled = false;
    const sorted = [...nodes].sort((a, b) => (a.decision_year || 0) - (b.decision_year || 0) || a.case_pk.localeCompare(b.case_pk));
    const laneCount = Math.max(1, Math.floor((chart.bottom - chart.top) / 42));
    const raw: Point[] = sorted.map((node, index) => {
      const targetY = chart.top + (index % laneCount) * 42;
      const x = node.tier === 'anchor' ? chart.anchorX : timelineX(node.decision_year || 0, minimum, maximum);
      return { ...node, x, fx: x, y: targetY, targetY, radius: Math.min(14, 6 + Math.sqrt(Math.log1p(node.cited_by || 0)) * 2) };
    });
    setPoints(raw);
    setSelected(null);

    // Keep years fixed on the horizontal axis while D3 separates crowded cases vertically.
    void import('d3-force').then(({ forceSimulation, forceY, forceCollide }) => {
      if (cancelled) return;
      const simulation = forceSimulation(raw).force('year-lane', forceY((point: Point) => point.targetY).strength(0.08)).force('separate-cases', forceCollide((point: Point) => point.radius + 5)).stop();
      for (let tick = 0; tick < 120; tick += 1) simulation.tick();
      if (!cancelled) setPoints(raw.map(point => ({ ...point, y: Math.max(chart.top + 8, Math.min(chart.bottom - 8, point.y)) })));
    }).catch(() => { /* The initial year-sorted layout remains usable if D3 fails to load. */ });
    return () => { cancelled = true; };
  }, [nodes, minimum, maximum]);

  if (!caseId && !topic) return <main><h1>Case timeline</h1><p>Open a case or topic timeline from its page.</p><Link to="/topics">Browse topics</Link></main>;
  if (request.isLoading) return <main><h1>Case timeline</h1><p>Loading timeline…</p></main>;
  if (request.isError) return <main role="alert"><h1>Case timeline</h1><p>Timeline failed to load.</p><button onClick={() => request.refetch()}>Retry</button></main>;
  const describe = (label: string) => label === 'followed/relied on' ? 'followed' : label;

  return <main className="timeline-page">
    <div className="page-heading"><div><h1>Case timeline</h1><p>{request.data?.note}</p></div><button aria-pressed={listView} onClick={() => setListView(value => !value)}>{listView ? 'Graph view' : 'List view'}</button></div>
    <div className="timeline-summary"><span><i className="anchor-dot"/> Older landmark cases</span><span><i className="core-dot"/> Core cases</span><span>{points.length} cases · {visibleEdges.length} visible citation links</span></div>
    <fieldset className="timeline-filters"><legend>Filter treatment links</legend>{labels.map(label => <label key={label}><input type="checkbox" checked={visible.includes(label)} onChange={() => setVisible(old => old.includes(label) ? old.filter(value => value !== label) : [...old, label])}/>{label}</label>)}</fieldset>
    {listView ? <div className="table-scroll"><table><caption>Cases in decision-year order</caption><thead><tr><th scope="col">Decision year</th><th scope="col">Case</th><th scope="col">Area</th><th scope="col">Cited by</th></tr></thead><tbody>{[...nodes].sort((a, b) => a.decision_year - b.decision_year).map(node => <tr key={node.case_pk}><td>{node.decision_year}</td><td><a href={node.pdf_url} target="_blank" rel="noreferrer">{node.title} · Open source PDF</a></td><td>{node.area}</td><td>{node.cited_by}</td></tr>)}</tbody></table></div> : <div className="timeline-layout">
      <div className="timeline-canvas" role="group" aria-label="Interactive case citation timeline"><svg viewBox="0 0 1200 650" aria-labelledby="timeline-title timeline-desc" role="group">
        <title id="timeline-title">Citation links between cases over time</title><desc id="timeline-desc">Older landmark cases are grouped at the left. The year axis shows the core collection range. Focus a case or citation link to read its details.</desc>
        <defs>{labels.map(label => <marker id={`arrow-${label.replaceAll('/', '-')}`} key={label} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill={colors[label]}/></marker>)}</defs>
        <rect x="0" y={chart.top} width={chart.left - 24} height={chart.bottom - chart.top} className="timeline-anchor-rail"/>
        <line x1={chart.left - 24} x2={chart.left - 24} y1={chart.top} y2={chart.bottom} className="timeline-rail-divider"/>
        <text x={chart.anchorX} y="32" textAnchor="middle" className="timeline-axis-title">Older landmarks</text>
        {ticks.map(year => { const x = timelineX(year, minimum, maximum); return <g key={year}><line x1={x} x2={x} y1={chart.top} y2={chart.bottom} className="timeline-gridline"/><text x={x} y="626" textAnchor="middle" className="timeline-year">{year}</text></g>; })}
        <text x={chart.left} y="32" className="timeline-axis-title">Core cases · decision year</text>
        {visibleEdges.map((edge, index) => { const from = pointById.get(edge.citing_pk); const to = pointById.get(edge.cited_pk); if (!from || !to) return null; const curve = ((index % 5) - 2) * 18; const middleX = (from.x + to.x) / 2; const middleY = (from.y + to.y) / 2 + curve; const isSelected = selectedIsEdge && selected.citing_pk === edge.citing_pk && selected.cited_pk === edge.cited_pk; return <path key={`${edge.citing_pk}-${edge.cited_pk}`} d={`M ${from.x} ${from.y} Q ${middleX} ${middleY} ${to.x} ${to.y}`} fill="none" stroke={colors[edge.label] || colors.cited} strokeWidth={isSelected ? 3.5 : 1.5} strokeOpacity={isSelected ? 1 : .32} strokeDasharray={dashes[edge.label] || undefined} markerEnd={`url(#arrow-${edge.label.replaceAll('/', '-')})`} tabIndex={0} role="button" aria-label={`${edge.label}: ${edge.evidence}`} onFocus={() => setSelected(edge)} onClick={() => setSelected(edge)} onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') setSelected(edge); }}/>; })}
        {points.map(point => { const isSelected = selectedCase?.case_pk === point.case_pk; return <g key={point.case_pk} tabIndex={0} role="button" aria-label={`${point.title}, ${point.decision_year}`} onFocus={() => setSelected(point)} onClick={() => setSelected(point)} onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') setSelected(point); }}><title>{point.title} · {point.decision_year} · {point.area}</title><circle className="timeline-node" cx={point.x} cy={point.y} r={isSelected ? point.radius + 4 : point.radius} fill={point.tier === 'anchor' ? '#838F58' : '#2F6B66'} stroke={isSelected ? '#3A241E' : '#F1F8F7'} strokeWidth={isSelected ? 3 : 2}/>{isSelected && <text x={point.x + 16} y={point.y - 12} className="timeline-node-label">{point.title.length > 46 ? `${point.title.slice(0, 43)}…` : point.title}</text>}</g>; })}
      </svg></div>
      <aside className="timeline-drawer" aria-live="polite"><h2>{selectedIsEdge ? 'Citation evidence' : 'Selected case'}</h2>{selectedIsEdge ? <><p className="treatment-chip" style={{ borderColor: colors[selected.label] }}>{selected.label} · {selected.source === 'headnote' ? 'headnote' : 'judgment text'}</p><blockquote>{selected.evidence || 'No evidence snippet is available.'}</blockquote><p className="timeline-source-links">{selectedCitingCase&&<a href={selectedCitingCase.pdf_url} target="_blank" rel="noreferrer">Open citing judgment PDF</a>}{selectedCitedCase&&<a href={selectedCitedCase.pdf_url} target="_blank" rel="noreferrer">Open cited judgment PDF</a>}</p></> : selectedCase ? <><h3>{selectedCase.title}</h3><p>{selectedCase.decision_year} · {selectedCase.scr_citation}</p><p>{selectedCase.area} · {selectedCase.bench_size}-judge bench</p><a href={selectedCase.pdf_url} target="_blank" rel="noreferrer">Open source judgment PDF</a></> : <p>Focus or select a node to inspect a case, or select a line to inspect its citation evidence.</p>}</aside>
    </div>}
    {request.data?.truncated && more < 80 && <button onClick={() => setMore(Math.min(80, more + 20))}>Show more cases</button>}
    <section className="timeline-legend"><h2>Treatment links</h2>{labels.map(label => <span key={label}><i style={{ borderTopColor: colors[label], borderTopStyle: dashes[label] ? 'dashed' : 'solid' }}/> {describe(label)}</span>)}</section>
  </main>;
}

