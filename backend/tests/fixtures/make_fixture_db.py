from __future__ import annotations
import json, os, re, sqlite3
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tests' / 'fixtures' / 'data'
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(17)
(OUT / 'nyora_slim.db').unlink(missing_ok=True)
conn = sqlite3.connect(OUT / 'nyora_slim.db')
conn.executescript('''
CREATE TABLE cases(case_pk TEXT PRIMARY KEY,title TEXT,petitioner TEXT,respondent TEXT,year INTEGER,decision_year INTEGER,decision_date TEXT,case_no TEXT,bench_size INTEGER,bench TEXT,author_judge TEXT,disposal_nature TEXT,scr_citation TEXT,neutral_citation TEXT,pdf_url TEXT,n_pages INTEGER,tier TEXT,headnote TEXT,issue TEXT,held TEXT,held_kind TEXT,acts TEXT,keywords TEXT,area_id TEXT,area TEXT,subtopic_key TEXT,subtopic TEXT,low_fit INTEGER,vec_row INTEGER,has_ai INTEGER,cites INTEGER,cited_by INTEGER,followed_by INTEGER,approved_by INTEGER,distinguished_by INTEGER,doubted_by INTEGER,overruled_by INTEGER,possibly_overruled_by INTEGER);
CREATE TABLE case_dna(case_pk TEXT PRIMARY KEY,outcome TEXT,statutes TEXT,acts_field TEXT,articles TEXT,keywords TEXT,issues TEXT,holdings TEXT,graph TEXT);
CREATE TABLE case_ai(case_pk TEXT PRIMARY KEY,summary TEXT,issues TEXT,holdings TEXT,reasoning TEXT,opinions_detected TEXT,judges_cited TEXT,model TEXT,n_statements INTEGER,ts TEXT);
CREATE TABLE edges(citing_pk TEXT,cited_pk TEXT,label TEXT,ov_status TEXT,source TEXT,mentions INTEGER,method TEXT,flags TEXT,evidence TEXT,PRIMARY KEY(citing_pk,cited_pk));
CREATE TABLE passages(passage_id INTEGER PRIMARY KEY,case_pk TEXT,idx INTEGER,kind TEXT,pdf_page INTEGER,char_start INTEGER,char_end INTEGER,score REAL,reasons TEXT,vec_row INTEGER,text TEXT);
CREATE TABLE areas(area_id TEXT PRIMARY KEY,name TEXT,description TEXT,n_cases INTEGER);
CREATE TABLE subtopics(subtopic_key TEXT PRIMARY KEY,area_id TEXT,name TEXT,description TEXT,keywords TEXT,n_cases INTEGER);
CREATE TABLE similar(case_pk TEXT,rank INTEGER,other_pk TEXT,score REAL,PRIMARY KEY(case_pk,rank));
CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);
CREATE VIRTUAL TABLE cases_fts USING fts5(title,headnote,issue,held,keywords,acts,content='cases',content_rowid='rowid');
CREATE VIRTUAL TABLE passages_fts USING fts5(text,content='passages',content_rowid='passage_id');
''')
areas=[('a01','Constitutional law'),('a02','Criminal law'),('a03','Property law'),('a04','Civil procedure')]
for a in areas: conn.execute('INSERT INTO areas VALUES(?,?,?,10)',(a[0],a[1],'Fixture area'))
for i,(aid,name) in enumerate(areas): conn.execute('INSERT INTO subtopics VALUES(?,?,?,?,?,10)',(f'{aid}.01',aid,name+' principles','Fixture topic',name.lower()))
labels=['cited','followed/relied on','distinguished','approved','doubted/not followed','overruled','possibly overruled']
case_rows=[]; passage_rows=[]
for i in range(40):
    pk=f'2020_{i+1}_1_{100+i}'; area=areas[i%4]; title=f'Fixture Case {i+1} v State'
    row=(pk,title,'Petitioner','State',2020,2011+i%15,f'20{i%10:02d}-01-01','W.P. '+str(i),2+(i%3),'Justice A, Justice B','Justice A','allowed',f'(2020) {i+1} SCC 1',None,'https://example.org/judgment.pdf',12,'core','A judgment about '+area[1].lower()+'. The court considered the relevant rule and its application.','What is the applicable rule?','The rule applies on these facts.','holding','Act 1',area[1].lower(),area[0],area[1],f'{area[0]}.01',area[1],0,i,int(i<2),i%8,i%5,0,0,0,0,0,0)
    case_rows.append(row)
    conn.execute('INSERT INTO cases VALUES('+','.join('?'*38)+')',row)
    pid=i+1; text='The court considered '+area[1].lower()+' and applied the legal rule to the facts.'
    passage_rows.append((pid,pk,0,'body',i+1,0,len(text),0.8,'fixture',pid-1,text))
    conn.execute('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?,?,?,?)',passage_rows[-1])
    conn.execute('INSERT INTO case_dna VALUES(?,?,?,?,?,?,?,?,?)',(pk,'Allowed','["Act 1"]','Act 1','["Article 14"]','["fixture"]','["Rule"]','["Applied"]','{}'))
    conn.execute('INSERT INTO similar VALUES(?,?,?,?)',(pk,1,f'2020_{((i+1)%40)+1}_1_{100+((i+1)%40)}',0.8))
    if i<2:
       conn.execute('INSERT INTO case_ai VALUES(?,?,?,?,?,?,?,?,?,?)',(pk,'Fixture extracted summary','[]','[]','[]','[]','[]','fixture',0,'now'))
    if i<7:
       citing=f'2020_{i+2}_1_{101+i}'
       conn.execute('INSERT INTO edges VALUES(?,?,?,?,?,?,?,?,?)',(citing,pk,labels[i],'verified' if i==5 else None,'headnote',1,'fixture','[]','The citing case considered this authority.'))
    conn.execute('INSERT INTO cases_fts(rowid,title,headnote,issue,held,keywords,acts) VALUES(?,?,?,?,?,?,?)',(i+1,title,row[17],row[18],row[19],row[22],row[21]))
    conn.execute('INSERT INTO passages_fts(rowid,text) VALUES(?,?)',(pid,text))
for k,v in {'built_at':'fixture','n_cases':'40','n_ai_cards':'2','n_edges':'7','n_passages':'40','embedding_model':'BAAI/bge-base-en-v1.5'}.items(): conn.execute('INSERT INTO meta VALUES(?,?)',(k,v))
conn.commit(); conn.close()
case=np.asarray(rng.normal(size=(40,768)),dtype=np.float32); case/=np.linalg.norm(case,axis=1,keepdims=True)
passages=np.asarray(rng.normal(size=(40,768)),dtype=np.float32); passages/=np.linalg.norm(passages,axis=1,keepdims=True)
np.save(OUT/'case_vectors.f16.npy',case.astype(np.float16)); np.save(OUT/'passage_vectors.f16.npy',passages.astype(np.float16))
(OUT/'case_ids.json').write_text(json.dumps([r[0] for r in case_rows])); (OUT/'passage_ids.json').write_text(json.dumps(list(range(1,41))))
(OUT/'vectors_manifest.json').write_text(json.dumps({'model':'BAAI/bge-base-en-v1.5','dim':768,'dtype':'float16','normalized':True,'query_prefix':'Represent this sentence for searching relevant passages: '}))



