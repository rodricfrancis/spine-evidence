"""Retrieve recent spinal infection literature via Europe PMC. Discovery only."""
import json, datetime, urllib.request, urllib.parse, time
from pathlib import Path
path=Path("evidence.json")
data=json.loads(path.read_text())
today=datetime.date.today()
start=today-datetime.timedelta(days=35)
base='(spondylodiscitis OR "vertebral osteomyelitis" OR "spinal implant infection" OR "spinal infection" OR "spine surgery infection" OR "spinal surgical site infection" OR "spinal epidural abscess")'
query=f'{base} AND FIRST_PDATE:[{start} TO {today}]'
records=[]
cursor="*"
for page in range(10):
    params=urllib.parse.urlencode({"query":query,"format":"json","resultType":"core","pageSize":100,"cursorMark":cursor})
    with urllib.request.urlopen("https://www.ebi.ac.uk/europepmc/webservices/rest/search?"+params,timeout=60) as response:
        result=json.load(response)
    batch=result.get("resultList",{}).get("result",[])
    records.extend(batch)
    next_cursor=result.get("nextCursorMark")
    if not batch or not next_cursor or next_cursor==cursor: break
    cursor=next_cursor
    time.sleep(0.5)
else:
    raise RuntimeError("Search exceeds pagination cap; no partial update committed")
existing=data.get("articles",[])
seen={str(a["id"]).lower() for a in existing}
for r in records:
    doi=r.get("doi")
    pmid=r.get("pmid")
    if not doi and not pmid: continue
    key=doi or "PMID "+pmid
    if key.lower() in seen or (pmid and "pmid "+pmid in seen): continue
    title=r.get("title","").strip()
    if not title: continue
    t=title.lower()
    if any(x in t for x in ("phage","coating","nanoparticle","dalbavancin","biofilm disruption")): cat="Innovation"
    elif any(x in t for x in ("guideline","consensus","recommendation")): cat="Guidelines"
    elif any(x in t for x in ("prophylaxis","prevention","risk factor","surgical site infection")): cat="Prevention"
    elif any(x in t for x in ("diagnos","biopsy","sequencing","culture","imaging")): cat="Diagnostics"
    elif any(x in t for x in ("implant","hardware","instrumentation","metalwork")): cat="Metalwork"
    elif any(x in t for x in ("surgery","surgical","debridement")): cat="Surgery"
    else: cat="Native infection"
    existing.append({"id":key,"title":title,"date":r.get("firstPublicationDate") or r.get("pubYear") or "Unknown","journal":r.get("journalTitle") or r.get("journalInfo",{}).get("journal",{}).get("title") or "Source metadata pending","category":cat,"status":"Automatically discovered · relevance and appraisal pending","summary":"Newly indexed candidate publication. Open the original source to assess relevance and findings.","critique":"Not yet appraised. Automated topic classification is provisional; no clinical recommendation is made.","url":"https://doi.org/"+doi if doi else "https://pubmed.ncbi.nlm.nih.gov/"+pmid+"/"})
    seen.add(key.lower())
    if pmid: seen.add("pmid "+pmid)
data.update(updated=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),articles=existing)
path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
print(f"Retrieved {len(records)} candidates; total records {len(existing)}")
