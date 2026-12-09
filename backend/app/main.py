from __future__ import annotations
import json, os, re, sqlite3
import time
from collections import defaultdict, deque
from pathlib import Path
from functools import lru_cache
from typing import Any
import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel

class Settings:
    data_dir=Path(os.getenv('NYORA_DATA_DIR', str(Path(__file__).resolve().parents[1] / 'tests/fixtures/data')))
    semantic=os.getenv('SEMANTIC','auto').lower()
    origins=[x.strip() for x in os.getenv('ALLOWED_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(',') if x.strip()]
    rate_limit=int(os.getenv('RATE_LIMIT','60'))

settings=Settings()
from app.data_files import ensure_data
ensure_data(settings.data_dir)

def database():
    # immutable read-only mode prevents accidental writes and avoids journal creation.
    uri=f"file:{(settings.data_dir/'nyora_slim.db').as_posix()}?mode=ro&immutable=1"
    conn=sqlite3.connect(uri,uri=True,check_same_thread=False); conn.row_factory=sqlite3.Row
    return conn

db=database()
manifest=json.loads((settings.data_dir/'vectors_manifest.json').read_text())
case_ids=json.loads((settings.data_dir/'case_ids.json').read_text())
passage_ids=json.loads((settings.data_dir/'passage_ids.json').read_text())
def load_vector(filename: str, ids: list[Any], table: str):
    path=settings.data_dir/filename
    if not path.exists(): raise RuntimeError(f'{filename}: file is missing')
    arr=np.load(path,mmap_mode='r')
    if arr.shape[0] != len(ids): raise RuntimeError(f'{filename}: vector row count does not match id list')
    if arr.shape[1] != int(manifest['dim']): raise RuntimeError(f'{filename}: dimension does not match manifest')
    return arr
case_vectors=load_vector('case_vectors.f16.npy',case_ids,'cases')
passage_vectors=load_vector('passage_vectors.f16.npy',passage_ids,'passages')
# Row order is part of the vector contract; duplicate or missing row numbers mislabel search results.
for table, expected in [('cases', len(case_ids)), ('passages', len(passage_ids))]:
    rows=db.execute(f'select vec_row from {table} order by vec_row').fetchall()
    row_numbers=[r[0] for r in rows]
    if len(row_numbers) != expected or len(set(row_numbers)) != expected:
        raise RuntimeError(f'{table}: vec_row values are missing or duplicated')
    if sorted(row_numbers) != list(range(expected)):
        raise RuntimeError(f'{table}: vec_row values do not match vector rows')
mode='keyword'
embedder=None
if settings.semantic in {'auto','on'}:
    try:
        from fastembed import TextEmbedding
        embedder=TextEmbedding(model_name='BAAI/bge-base-en-v1.5'); mode='hybrid'
    except Exception as exc:
        # Keep the API available when the optional semantic dependency or model
        # is unavailable. Search responses and /api/meta expose keyword mode.
        mode='keyword'

app=FastAPI(title='Nyora API',version='0.1.0')
app.add_middleware(GZipMiddleware,minimum_size=500)
app.add_middleware(CORSMiddleware,allow_origins=settings.origins,allow_methods=['GET'],allow_headers=['*'])
_request_times: dict[str,deque[float]]=defaultdict(deque)

@app.middleware('http')
async def limit_requests(request, call_next):
    # A small per-process sliding window protects a public, read-only service.
    now=time.monotonic(); address=request.client.host if request.client else 'unknown'
    times=_request_times[address]
    while times and now-times[0]>=60: times.popleft()
    if len(times)>=settings.rate_limit:
        from fastapi.responses import JSONResponse
        return JSONResponse({'detail':'Request limit reached. Try again in a minute.'},status_code=429)
    times.append(now)
    return await call_next(request)

class SearchResult(BaseModel):
    case: dict[str,Any]; score: float; why: dict[str,Any]; passages: list[dict[str,Any]]
class SearchResponse(BaseModel):
    mode: str; relaxed: bool; page: int; per_page: int; total_estimate: int; facets: dict[str,Any]; results: list[SearchResult]

def safe_fts(text: str) -> str:
    # Preserve explicit phrases, but quote every term so operators stay literal.
    pieces=re.findall(r'"([^"]+)"|(\S+)',text)
    tokens=[phrase or word.strip('"') for phrase,word in pieces]
    tokens=[token.replace('"','""') for token in tokens if token]
    return ' AND '.join('"'+token+'"' for token in tokens) or '""'

def highlight_offsets(text: str, query: str) -> list[list[int]]:
    terms=[part.strip('"') for part in query.split() if part.strip('"')]
    return [[match.start(),match.end()] for term in terms if term
            for match in re.finditer(re.escape(term),text,re.IGNORECASE)]

def card(row):
    d=dict(row)
    d['treatment_counts']={k:d.get(k+'_by',0) for k in ('followed','approved','distinguished','doubted','overruled','possibly_overruled')}
    d['snippet']=(d.get('headnote') or '')[:280]
    return {k:d.get(k) for k in ('case_pk','title','decision_year','decision_date','bench_size','tier','area_id','area','subtopic_key','subtopic','low_fit','has_ai','cited_by','treatment_counts','scr_citation','author_judge','pdf_url','snippet')}

def parsed(value):
    if not value: return []
    try: return json.loads(value)
    except (ValueError,TypeError): return value

@lru_cache(maxsize=1)
def treatment_window():
    row=db.execute('select min(c.decision_year) as min_year,max(c.decision_year) as max_year from edges e join cases c on c.case_pk=e.citing_pk').fetchone()
    return {'min':row['min_year'],'max':row['max_year']}

@app.get('/api/health')
def health(): return {'status':'ok'}

@app.get('/api/meta')
def meta():
    counts={r['tier']:{'min':r['lo'],'max':r['hi'],'count':r['n']} for r in db.execute('select tier,min(decision_year) lo,max(decision_year) hi,count(*) n from cases group by tier')}
    counts['all']={'min':min((v['min'] for v in counts.values()),default=None),'max':max((v['max'] for v in counts.values()),default=None),'count':db.execute('select count(*) from cases').fetchone()[0]}
    areas=[dict(r) for r in db.execute('select * from areas order by name')]
    return {'mode':mode,'counts':counts,'years':counts,'treatment_window':treatment_window(),'areas':areas,'labels':{r['label']:r['n'] for r in db.execute('select label,count(*) n from edges group by label')},'build_info':dict(db.execute('select key,value from meta'))}

@app.get('/api/search',response_model=SearchResponse)
@lru_cache(maxsize=128)
def search(q: str=Query(min_length=1,max_length=300), mode_: str=Query('hybrid',alias='mode'), area: str|None=None, subtopic: str|None=None, year_from: int|None=None, year_to: int|None=None, bench_min: int|None=None, tier: str|None=None, treated: str|None=None, has_ai: bool|None=None, sort: str='relevance', page: int=1, per_page: int=10):
    if per_page<1 or per_page>30 or page<1: raise HTTPException(422,'page must be positive and per_page must be 1 to 30')
    exact=[]
    norm=''.join(c.lower() for c in q if c.isalnum())
    if norm:
        # Citation formats vary in punctuation, so compare their alphanumeric forms.
        exact=[r['case_pk'] for r in db.execute('select case_pk,scr_citation,neutral_citation from cases')
               if any(''.join(c.lower() for c in (r[field] or '') if c.isalnum())==norm
                      for field in ('scr_citation','neutral_citation'))]
    query=safe_fts(q)
    ids=list(exact)
    try:
        ids += [r[0] for r in db.execute('select rowid from cases_fts where cases_fts match ? order by bm25(cases_fts,8,2,3,3,2,2) limit 100',(query,))]
    except sqlite3.Error: pass
    relaxed=False
    if len(ids)<10:
        relaxed=True
        try: ids += [r[0] for r in db.execute('select rowid from cases_fts where cases_fts match ? limit 100',' OR '.join('"'+t+'"' for t in q.split()))]
        except sqlite3.Error: pass
    passage_hits=[]
    try: passage_hits=db.execute('select p.passage_id,p.case_pk,p.text,bm25(passages_fts) score from passages_fts join passages p on p.passage_id=passages_fts.rowid where passages_fts match ? order by score limit 300',(query,)).fetchall()
    except sqlite3.Error: pass
    ids += [r['case_pk'] for r in passage_hits]
    semantic_scores={}
    semantic_ranks={}
    if embedder is not None and mode_ in {'hybrid','semantic'}:
        # Score memory-mapped passage rows in small chunks to keep peak RAM bounded.
        prefix=manifest.get('query_prefix','')
        query_vector=np.asarray(next(iter(embedder.embed([prefix+q]))),dtype=np.float32)
        query_vector/=np.linalg.norm(query_vector) or 1
        best=[]
        for start in range(0,len(passage_ids),16000):
            scores=np.asarray(passage_vectors[start:start+16000],dtype=np.float32) @ query_vector
            best.extend((float(score),start+i) for i,score in enumerate(scores))
        best.sort(reverse=True); best=best[:300]
        for semantic_rank,(score,row_number) in enumerate(best):
            passage=db.execute('select passage_id,case_pk,text from passages where vec_row=?',(row_number,)).fetchone()
            if passage:
                passage_hits.append({'passage_id':passage['passage_id'],'case_pk':passage['case_pk'],'text':passage['text'],'score':score,'semantic':True})
                semantic_scores[passage['case_pk']]=max(score,semantic_scores.get(passage['case_pk'],-1))
                semantic_ranks[passage['case_pk']]=min(semantic_rank,semantic_ranks.get(passage['case_pk'],semantic_rank))
        ids += list(semantic_scores)
    unique=list(dict.fromkeys(ids))
    candidates=[]
    for rank,pk in enumerate(unique):
        row=db.execute('select * from cases where case_pk=?',(pk,)).fetchone()
        if not row: continue
        if area and row['area_id']!=area or subtopic and row['subtopic_key']!=subtopic or tier and row['tier']!=tier: continue
        if year_from and row['decision_year']<year_from or year_to and row['decision_year']>year_to or bench_min and row['bench_size']<bench_min or has_ai is not None and bool(row['has_ai'])!=has_ai: continue
        if treated and not db.execute('select 1 from edges where cited_pk=? and label=?',(pk,treated)).fetchone(): continue
        case=card(row); evidence=[{'text':x['text'][:600],'pdf_page':None,'highlights':[] if isinstance(x,dict) and x.get('semantic') else highlight_offsets(x['text'][:600],q),'channel':'semantic' if isinstance(x,dict) and x.get('semantic') else 'passage'} for x in passage_hits if x['case_pk']==pk][:3]
        channels=['citation'] if pk in exact else (['title'] if rank < 100 else [])
        if any(x['case_pk']==pk and not (isinstance(x,dict) and x.get('semantic')) for x in passage_hits): channels.append('passage')
        if pk in semantic_scores: channels.append('semantic')
        cosine=semantic_scores.get(pk)
        band='strong' if cosine is not None and cosine>=0.65 else 'moderate' if cosine is not None and cosine>=0.45 else 'weak' if cosine is not None else None
        score=1/(60+rank+1)
        if pk in semantic_ranks: score+=1/(60+semantic_ranks[pk]+1)
        score+=0.05*np.log1p(row['cited_by'] or 0)
        candidates.append({'case':case,'score':score,'why':{'channels':channels,'matched_terms':q.split(),'semantic_band':band,'cited_by':row['cited_by']},'passages':evidence})
    if sort=='year_desc': candidates.sort(key=lambda x:x['case']['decision_year'] or 0,reverse=True)
    elif sort=='year_asc': candidates.sort(key=lambda x:x['case']['decision_year'] or 0)
    elif sort=='cited_by': candidates.sort(key=lambda x:x['case']['cited_by'] or 0,reverse=True)
    else: candidates.sort(key=lambda x:x['score'],reverse=True)
    offset=(page-1)*per_page
    facets={'areas':{},'decades':{},'bench_sizes':{}}
    for result in candidates:
        c=result['case']; facets['areas'][c['area']]=facets['areas'].get(c['area'],0)+1
        decade=(c['decision_year']//10)*10 if c['decision_year'] else None
        facets['decades'][str(decade)]=facets['decades'].get(str(decade),0)+1
        facets['bench_sizes'][str(c['bench_size'])]=facets['bench_sizes'].get(str(c['bench_size']),0)+1
    return {'mode':'hybrid' if mode_!='keyword' and mode=='hybrid' else 'keyword','relaxed':relaxed,'page':page,'per_page':per_page,'total_estimate':len(candidates),'facets':facets,'results':candidates[offset:offset+per_page]}

@app.get('/api/cases/{case_pk}')
@lru_cache(maxsize=1024)
def get_case(case_pk: str):
    row=db.execute('select * from cases where case_pk=?',(case_pk,)).fetchone()
    if not row: raise HTTPException(404,'Case not found')
    data=dict(row); data['dna']={k:parsed(v) for k,v in dict(db.execute('select * from case_dna where case_pk=?',(case_pk,)).fetchone() or {}).items() if k!='case_pk'}
    data['ai']=dict(db.execute('select * from case_ai where case_pk=?',(case_pk,)).fetchone() or {}) or None
    incoming=db.execute('select label,count(*) n from edges where cited_pk=? group by label',(case_pk,)).fetchall()
    outgoing=db.execute('select label,count(*) n from edges where citing_pk=? group by label',(case_pk,)).fetchall()
    data['treatment_summary']={r['label']:r['n'] for r in incoming}; data['outgoing_summary']={r['label']:r['n'] for r in outgoing}
    data['treatment_summary']['distinct_citing_cases']=db.execute('select count(distinct citing_pk) from edges where cited_pk=?',(case_pk,)).fetchone()[0]
    data['treatment_window']=treatment_window()
    return data

@app.get('/api/cases/{case_pk}/passages')
def passages(case_pk: str, kind: str|None=None, offset: int=0, limit: int=50):
    if not db.execute('select 1 from cases where case_pk=?',(case_pk,)).fetchone(): raise HTTPException(404,'Case not found')
    rows=db.execute('select * from passages where case_pk=? and (? is null or kind=?) order by idx limit ? offset ?',(case_pk,kind,kind,min(limit,100),offset)).fetchall()
    return {'items':[dict(r) for r in rows],'offset':offset,'limit':min(limit,100)}

@app.get('/api/cases/{case_pk}/citations')
def citations(case_pk: str,direction: str='cited_by',label: str|None=None,offset: int=0,limit: int=30,sort: str='year_desc'):
    field='citing_pk' if direction=='cited_by' else 'cited_pk'; other='cited_pk' if direction=='cited_by' else 'citing_pk'
    rows=db.execute(f'select e.*,c.* from edges e join cases c on c.case_pk=e.{field} where e.{other}=? and (? is null or e.label=?) order by c.decision_year desc limit ? offset ?', (case_pk,label,label,min(limit,100),offset)).fetchall()
    return {'items':[{'case':card(r),'label':r['label'],'ov_status':r['ov_status'],'source':r['source'],'flags':parsed(r['flags']),'evidence':r['evidence']} for r in rows],'offset':offset,'limit':min(limit,100)}

@app.get('/api/cases/{case_pk}/similar')
def similar(case_pk: str):
    rows=db.execute('select s.score,c.* from similar s join cases c on c.case_pk=s.other_pk where s.case_pk=? order by s.rank',(case_pk,)).fetchall()
    return {'items':[{'score':r['score'],'case':card(r)} for r in rows]}

@app.get('/api/topics')
def topics():
    areas=[]
    for row in db.execute('select * from areas order by name'):
        area=dict(row)
        area['subtopics']=[dict(item) for item in db.execute('select * from subtopics where area_id=? order by name',(area['area_id'],))]
        areas.append(area)
    return {'areas':areas}

@app.get('/api/topics/{area_id}')
def area_topics(area_id: str):
    area=db.execute('select * from areas where area_id=?',(area_id,)).fetchone()
    if not area: raise HTTPException(404,'Area not found')
    return {'area':dict(area),'subtopics':[dict(row) for row in db.execute('select * from subtopics where area_id=? order by name',(area_id,))]}

@app.get('/api/topics/{subtopic_key}/cases')
def topic_cases(subtopic_key: str,sort: str='cited_by',offset: int=0,limit: int=30):
    order={'cited_by':'cited_by desc','year_desc':'decision_year desc','year_asc':'decision_year asc'}.get(sort,'cited_by desc')
    return {'items':[card(r) for r in db.execute(f'select * from cases where subtopic_key=? order by {order} limit ? offset ?',(subtopic_key,min(limit,100),offset))]}
@app.get('/api/cases/{case_pk}/graph')
def graph(case_pk: str,depth: int=1,labels: str|None=None,max_nodes: int=60):
    if depth not in (1,2): raise HTTPException(422,'depth must be 1 or 2')
    selected=[x.strip() for x in labels.split(',')] if labels else []
    seen={case_pk}; frontier={case_pk}; found=[]
    for _ in range(depth):
        if not frontier: break
        marks=','.join('?' for _ in frontier)
        rows=db.execute(f'select * from edges where citing_pk in ({marks}) or cited_pk in ({marks})',(*frontier,*frontier)).fetchall()
        next_frontier=set()
        for row in rows:
            if selected and row['label'] not in selected: continue
            found.append(dict(row)); other=row['cited_pk'] if row['citing_pk'] in frontier else row['citing_pk']
            if other not in seen: next_frontier.add(other)
        frontier=next_frontier-seen; seen.update(frontier)
    all_nodes=list(seen); omitted=max(0,len(all_nodes)-max_nodes); keep=set(all_nodes[:max_nodes])
    return {'nodes':[card(r) for pk in keep if (r:=db.execute('select * from cases where case_pk=?',(pk,)).fetchone())],'edges':[e for e in found if e['citing_pk'] in keep and e['cited_pk'] in keep],'truncated':omitted>0,'omitted':omitted}

@app.get('/api/timeline')
def timeline(case: str|None=None,subtopic: str|None=None,topic: str|None=None,direction: str='both',labels: str|None=None,depth: int=1,top: int=40,max_nodes: int=40):
    subtopic=subtopic or topic
    if bool(case)==bool(subtopic): raise HTTPException(422,'Provide exactly one of case or subtopic')
    if case:
        graph_data=graph(case,depth,labels,min(max_nodes,80))
        keys={n['case_pk'] for n in graph_data['nodes']}
        nodes=graph_data['nodes']; edge_rows=graph_data['edges']; truncated=graph_data['truncated']
    else:
        keys={r['case_pk'] for r in db.execute('select case_pk from cases where subtopic_key=? order by cited_by desc limit ?',(subtopic,min(top,80)))}
        nodes=[card(r) for pk in keys if (r:=db.execute('select * from cases where case_pk=?',(pk,)).fetchone())]
        marks=','.join('?' for _ in keys) or "''"
        edge_rows=[dict(r) for r in db.execute(f'select * from edges where citing_pk in ({marks}) and cited_pk in ({marks})',(*keys,*keys))]; truncated=len(keys)>=min(top,80)
    nodes.sort(key=lambda n:n.get('decision_year') or 0)
    window=treatment_window()
    return {'nodes':nodes,'edges':edge_rows,'truncated':truncated,'note':f"Older landmark cases are shown first. Treatment coverage is limited to citing judgments from {window['min']} to {window['max']}; earlier years are not implied."}

@app.get('/api/divergences')
def divergences(area: str|None=None,subtopic: str|None=None,offset: int=0,limit: int=30):
    # Find only cases with both kinds of treatment before fetching their evidence.
    limit=max(1,min(limit,100)); offset=max(0,offset)
    sql="""select c.* from cases c
        where (? is null or c.area_id=?) and (? is null or c.subtopic_key=?)
        and exists (select 1 from edges e where e.cited_pk=c.case_pk and e.label in ('followed/relied on','approved'))
        and exists (select 1 from edges e where e.cited_pk=c.case_pk and e.label in ('doubted/not followed','distinguished','overruled'))
        order by c.cited_by desc limit ? offset ?"""
    matches=[]
    for row in db.execute(sql,(area,area,subtopic,subtopic,limit,offset)):
        pk=row['case_pk']
        # Include the later judgment title so reviewers can open the source case directly.
        positive=db.execute("select e.*,c.title as citing_title,c.decision_year as citing_year,c.pdf_url as citing_pdf_url from edges e join cases c on c.case_pk=e.citing_pk where e.cited_pk=? and e.label in ('followed/relied on','approved')",(pk,)).fetchall()
        negative=db.execute("select e.*,c.title as citing_title,c.decision_year as citing_year,c.pdf_url as citing_pdf_url from edges e join cases c on c.case_pk=e.citing_pk where e.cited_pk=? and e.label in ('doubted/not followed','distinguished','overruled')",(pk,)).fetchall()
        matches.append({'case':card(row),'positive':[dict(e) for e in positive],'negative':[dict(e) for e in negative],'note':'Flagged for a human to read.'})
    flags=[dict(e) for e in db.execute("select e.*,c.title as cited_title,c.pdf_url as cited_pdf_url,x.title as citing_title,x.pdf_url as citing_pdf_url from edges e join cases c on c.case_pk=e.cited_pk join cases x on x.case_pk=e.citing_pk where e.flags like '%smaller_bench%' and (? is null or c.area_id=?) limit ? offset ?",(area,area,limit,offset))]
    return {'mixed_treatment':matches,'smaller_bench':flags}


