import { Link, useParams } from 'react-router-dom';
import { useApi, type Card } from '../api';

type TopicData = { areas: Array<any> };
export function TopicsPage() {
  const request = useApi<TopicData>('/api/topics');
  if (request.isLoading) return <main><h1>Topics</h1><p>Loading topics…</p></main>;
  if (request.isError) return <main role="alert"><h1>Topics</h1><p>Topics failed to load.</p><button onClick={() => request.refetch()}>Retry</button></main>;
  return <main className="topics-page"><h1>Topics</h1><p>Browse judgments by area and sub-topic.</p><div className="topic-index">{(request.data?.areas || []).map(area => <section key={area.area_id}><h2><Link to={`/topics/${area.area_id}`}>{area.name}</Link></h2><p>{area.description}</p><p>{area.n_cases} cases</p><ul>{area.subtopics.map((topic: any) => <li key={topic.subtopic_key}><Link to={`/topics/${area.area_id}/${topic.subtopic_key}`}>{topic.name}</Link> <span>{topic.n_cases}</span></li>)}</ul></section>)}</div></main>;
}

export function AreaPage() {
  const { areaId = '' } = useParams();
  const request = useApi<any>(`/api/topics/${encodeURIComponent(areaId)}`);
  if (request.isLoading) return <main><h1>Loading area</h1></main>;
  if (request.isError) return <main role="alert"><h1>Area unavailable</h1><button onClick={() => request.refetch()}>Retry</button></main>;
  return <main><p><Link to="/topics">Topics</Link></p><h1>{request.data.area.name}</h1><p>{request.data.area.description}</p><ul className="subtopic-list">{request.data.subtopics.map((topic: any) => <li key={topic.subtopic_key}><h2><Link to={`/topics/${areaId}/${topic.subtopic_key}`}>{topic.name}</Link></h2><p>{topic.description}</p><p>Keywords: {topic.keywords}</p><p>{topic.n_cases} cases</p></li>)}</ul></main>;
}

export function TopicCasesPage() {
  const { areaId = '', subKey = '' } = useParams();
  const request = useApi<{ items: Card[] }>(`/api/topics/${encodeURIComponent(subKey)}/cases?sort=cited_by`);
  if (request.isLoading) return <main><h1>Loading topic cases</h1></main>;
  if (request.isError) return <main role="alert"><h1>Topic cases unavailable</h1><button onClick={() => request.refetch()}>Retry</button></main>;
  const cases = request.data?.items || [];
  const title = cases[0]?.subtopic || subKey;
  return <main><p><Link to={`/topics/${areaId}`}>Topics in this area</Link></p><h1>{title}</h1><Link className="button" to={`/timeline?topic=${encodeURIComponent(subKey)}`}>See this topic over time</Link><div className="topic-cases">{cases.map(item => <article key={item.case_pk}><h2><Link to={`/cases/${encodeURIComponent(item.case_pk)}`}>{item.title}</Link></h2><p>{item.decision_year} · {item.scr_citation} · cited by {item.cited_by}</p><p>{item.snippet}</p>{item.pdf_url&&<a href={item.pdf_url} target="_blank" rel="noreferrer">Open source judgment PDF</a>}</article>)}{!cases.length && <p>No cases are listed for this topic.</p>}</div></main>;
}
