
import asyncio,json,time
from scraper import main as m
t=time.time();p,stats,iss=asyncio.run(m.run_all_scrapers());el=round(time.time()-t)
u=m.deduplicate_within_run(m.final_filter(p));new=m.filter_new_postings(u,m.load_history());m.create_excel(new,iss)
json.dump(dict(sec=el,stats=stats,issues=[(i.company,i.status,i.details[:200]) for i in iss],unique=len(u),new=[(n.company,n.title,n.location,n.date_posted,n.url) for n in new]),open('/tmp/full.json','w'))
