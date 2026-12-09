import json, random, statistics, time, urllib.parse, urllib.request
queries=['anticipatory bail','right to privacy','Article 14','constitutional structure','property dispute','natural justice','criminal appeal','contract interpretation','equality before law','land acquisition']*5
samples=[]
for query in queries:
 start=time.perf_counter(); url='http://127.0.0.1:8000/api/search?q='+urllib.parse.quote(query)
 try:
  with urllib.request.urlopen(url,timeout=5) as response: response.read()
 except Exception as exc: print(f'Query failed: {exc}')
 samples.append((time.perf_counter()-start)*1000)
samples.sort(); print(f'p50={statistics.median(samples):.1f} ms p95={samples[int(.95*(len(samples)-1))]:.1f} ms n={len(samples)}')
