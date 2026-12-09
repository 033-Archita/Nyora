import { useState } from 'react';
import { useApi } from '../api';

function Evidence({ edge }: { edge: any }) {
  return <blockquote className="review-evidence">
    <strong>{edge.label} · {edge.source === 'headnote' ? 'headnote' : 'judgment text'}</strong>
    <p>{edge.evidence || 'No evidence snippet is available.'}</p>
    <small>Reported in {edge.citing_pdf_url ? <a href={edge.citing_pdf_url} target="_blank" rel="noreferrer">{edge.citing_title || edge.citing_pk}</a> : (edge.citing_title || edge.citing_pk)}{edge.citing_year ? ` (${edge.citing_year})` : ''}{edge.citing_pdf_url && <> · <a href={edge.citing_pdf_url} target="_blank" rel="noreferrer">Open source PDF</a></>}</small>
  </blockquote>;
}

export default function ReviewPage() {
  const [area, setArea] = useState('');
  const areas = useApi<any>('/api/meta');
  const request = useApi<any>(`/api/divergences${area ? `?area=${encodeURIComponent(area)}` : ''}`);
  const rows = request.data?.mixed_treatment || [];
  const flags = request.data?.smaller_bench || [];
  const total = rows.length + flags.length;

  return <main className="review-page">
    <header className="review-intro">
      <h1>Review queue</h1>
      <p>Start with cases where later judgments show different treatment, then inspect the quoted source before drawing a conclusion.</p>
      <p>These are review leads. Treatment labels are mostly automatic and may be incomplete or wrong.</p>
    </header>
    <section className="review-controls" aria-label="Review queue filters">
      <label>Area of law<select value={area} onChange={event => setArea(event.target.value)}>
        <option value="">All areas</option>
        {(areas.data?.areas || []).map((item: any) => <option value={item.area_id} key={item.area_id}>{item.name}</option>)}
      </select></label>
      {request.data && <p>{total} review {total === 1 ? 'lead' : 'leads'} in this view</p>}
    </section>
    {request.isLoading && <p>Loading review items…</p>}
    {request.isError && <section role="alert"><h2>Review queue unavailable</h2><p>{request.error instanceof Error ? request.error.message : 'The review request failed.'}</p><button onClick={() => request.refetch()}>Retry loading review items</button></section>}

    <section><h2>Mixed later treatment</h2>
      <p>These authorities have both positive and negative treatment labels in the collection. Read the citing judgments below.</p>
      {rows.map((row: any) => <article className="review-item" key={row.case.case_pk}>
        <h3><a href={row.case.pdf_url} target="_blank" rel="noreferrer">{row.case.title}</a></h3>
        <p>{row.case.decision_year} · {row.case.scr_citation || 'Citation not recorded'}</p>
        <h4>Positive treatment</h4>{row.positive.map((edge: any, index: number) => <Evidence key={`positive-${index}`} edge={edge} />)}
        <h4>Negative treatment</h4>{row.negative.map((edge: any, index: number) => <Evidence key={`negative-${index}`} edge={edge} />)}
      </article>)}
      {request.data && !rows.length && <p>No mixed-treatment cases match this area. Try another area or check the smaller bench flags below.</p>}
    </section>
    <section><h2>Smaller bench flags</h2>
      <p>A flag marks a citation where the later bench was smaller. Open both cases and read the evidence in context.</p>
      {flags.map((edge: any) => <article className="review-item" key={`${edge.citing_pk}-${edge.cited_pk}`}>
        <h3>{edge.cited_pdf_url ? <a href={edge.cited_pdf_url} target="_blank" rel="noreferrer">{edge.cited_title}</a> : edge.cited_title}</h3>
        <p>Later judgment: {edge.citing_pdf_url ? <a href={edge.citing_pdf_url} target="_blank" rel="noreferrer">{edge.citing_title}</a> : edge.citing_title}</p>
        <blockquote className="review-evidence"><strong>{edge.label} · {edge.source === 'headnote' ? 'headnote' : 'judgment text'}</strong><p>{edge.evidence || 'No evidence snippet is available.'}</p><small>{edge.citing_pdf_url&&<a href={edge.citing_pdf_url} target="_blank" rel="noreferrer">Open later judgment PDF</a>} {edge.cited_pdf_url&&<a href={edge.cited_pdf_url} target="_blank" rel="noreferrer">Open cited judgment PDF</a>}</small></blockquote>
      </article>)}
      {request.data && !flags.length && <p>No smaller-bench flags match this area.</p>}
    </section>
  </main>;
}
