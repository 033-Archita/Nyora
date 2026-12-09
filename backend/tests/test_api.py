from fastapi.testclient import TestClient
from app.main import app, safe_fts
client=TestClient(app)
def test_fts_safe():
    # Operators are quoted as ordinary words, so hostile syntax stays literal.
    assert safe_fts(' OR ( NEAR {') == '"OR" AND "(" AND "NEAR" AND "{"'
def test_health_meta():
    assert client.get('/api/health').json()['status']=='ok'
    assert 'years' in client.get('/api/meta').json()
def test_search_and_case():
    result=client.get('/api/search',params={'q':'Constitutional law'}); assert result.status_code==200
    pk=result.json()['results'][0]['case']['case_pk']
    assert client.get('/api/cases/'+pk).status_code==200
    assert client.get('/api/cases/'+pk+'/passages').status_code==200
def test_missing_case(): assert client.get('/api/cases/missing').status_code==404
def test_search_validation(): assert client.get('/api/search',params={'q':''}).status_code==422

def test_collection_endpoints():
    topics=client.get('/api/topics').json(); assert topics['areas']
    key=topics['areas'][0]['subtopics'][0]['subtopic_key']
    area_id=topics['areas'][0]['area_id']
    assert client.get(f'/api/topics/{area_id}').status_code==200
    assert client.get(f'/api/topics/{key}/cases').status_code==200
    ids=[f'2020_{i}_1_{99+i}' for i in (1,2,3,4)]
    assert client.get('/api/timeline',params={'subtopic':key}).status_code==200
    assert client.get('/api/timeline',params={'case':ids[0]}).status_code==200
    assert client.get('/api/divergences').status_code==200
    assert client.get(f'/api/cases/{ids[0]}/citations').status_code==200
    assert client.get(f'/api/cases/{ids[0]}/similar').status_code==200
    assert client.get(f'/api/cases/{ids[0]}/graph').status_code==200

