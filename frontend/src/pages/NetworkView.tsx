import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useApi } from '../api';

const colors: Record<string, string> = {
  cited: '#7A5648',
  'followed/relied on': '#5E6A3A',
  approved: '#2F6B66',
  distinguished: '#7F5614',
  'doubted/not followed': '#9C3F55',
  overruled: '#9C3F55',
};

const width = 1000;
const height = 560;

export default function NetworkView({ caseId }: { caseId: string }) {
  const [depth, setDepth] = useState(1);
  const [points, setPoints] = useState<Array<any>>([]);
  const [selectedId, setSelectedId] = useState(caseId);
  const request = useApi<any>(`/api/cases/${encodeURIComponent(caseId)}/graph?depth=${depth}&max_nodes=60`);
  const nodes = request.data?.nodes || [];
  const edges = request.data?.edges || [];

  useEffect(() => {
    let cancelled = false;
    const arranged = nodes.map((node: any, index: number) => {
      const angle = index * 2.4;
      return {
        ...node,
        x: width / 2 + Math.cos(angle) * 180,
        y: height / 2 + Math.sin(angle) * 150,
      };
    });

    // Load the graph layout only when this tab opens.
    void import('d3-force').then(({ forceCenter, forceCollide, forceManyBody, forceX, forceY, forceSimulation }) => {
      if (cancelled) return;
      const simulation = forceSimulation(arranged)
        .force('center', forceCenter(width / 2, height / 2))
        .force('charge', forceManyBody().strength(-90))
        .force('x', forceX(width / 2).strength(0.08))
        .force('y', forceY(height / 2).strength(0.08))
        .force('collide', forceCollide(15))
        .stop();
      for (let tick = 0; tick < 180; tick += 1) simulation.tick();
      if (!cancelled) setPoints(arranged);
    }).catch(() => {
      if (!cancelled) setPoints(arranged);
    });

    return () => { cancelled = true; };
  }, [nodes]);

  useEffect(() => {
    setSelectedId(caseId);
  }, [caseId]);

  useEffect(() => {
    if (nodes.length && !nodes.some((node: any) => node.case_pk === selectedId)) {
      setSelectedId(nodes[0].case_pk);
    }
  }, [nodes, selectedId]);

  const pointMap = useMemo(() => new Map(points.map(point => [point.case_pk, point])), [points]);
  const selected = points.find(point => point.case_pk === selectedId);

  if (request.isLoading) return <p>Loading case network…</p>;
  if (request.isError) return <p role="alert">Network failed to load. <button onClick={() => request.refetch()}>Retry</button></p>;

  return (
    <section className="network-view">
      <div className="actions">
        <h2>Case network</h2>
        <label>Depth
          <select value={depth} onChange={event => setDepth(Number(event.target.value))}>
            <option value={1}>One step</option>
            <option value={2}>Two steps</option>
          </select>
        </label>
      </div>

      {selected && <div className="network-selection" aria-live="polite">
        <h3>{selected.title}</h3>
        <p>{selected.decision_year} · {selected.area || 'Area not recorded'} · {selected.scr_citation || 'Citation not recorded'}</p>
        <Link to={`/cases/${encodeURIComponent(selected.case_pk)}`}>Open case overview</Link>
        {selected.pdf_url && <a href={selected.pdf_url} target="_blank" rel="noreferrer">Open judgment PDF</a>}
      </div>}

      {!points.length && <p>No connected cases are available for this network.</p>}
      {!!points.length && <div className="network-canvas">
        <svg viewBox={`0 0 ${width} ${height}`} role="group" aria-label="Citation network around this case">
          {edges.map((edge: any) => {
            const from = pointMap.get(edge.citing_pk);
            const to = pointMap.get(edge.cited_pk);
            return from && to ? <line
              key={`${edge.citing_pk}-${edge.cited_pk}`}
              className={edge.citing_pk === selectedId || edge.cited_pk === selectedId ? 'network-edge is-connected' : 'network-edge'}
              x1={from.x} y1={from.y} x2={to.x} y2={to.y}
              stroke={colors[edge.label] || colors.cited}
            ><title>{edge.label}: {edge.evidence || 'No evidence snippet available.'}</title></line> : null;
          })}
          {points.map(point => <g
            key={point.case_pk}
            className={`network-node${point.case_pk === selectedId ? ' is-selected' : ''}`}
            transform={`translate(${point.x}, ${point.y})`}
            tabIndex={0}
            role="button"
            aria-label={`${point.title}, ${point.decision_year}. Select case.`}
            aria-pressed={point.case_pk === selectedId}
            onFocus={() => setSelectedId(point.case_pk)}
            onClick={() => setSelectedId(point.case_pk)}
            onKeyDown={event => {
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                setSelectedId(point.case_pk);
              }
            }}
          >
            <circle r={point.case_pk === selectedId ? 12 : 8} />
            <text x="14" y="4">{point.title.length > 52 ? `${point.title.slice(0, 49)}…` : point.title}</text>
            <title>{point.title} · {point.decision_year}</title>
          </g>)}
        </svg>
      </div>}

      <div className="timeline-legend">
        {Object.entries(colors).map(([label, color]) => <span key={label} style={{ color }}>● {label}</span>)}
      </div>
      {request.data?.truncated && <p>The graph is truncated. {request.data?.omitted || 0} connected cases were omitted.</p>}
    </section>
  );
}
