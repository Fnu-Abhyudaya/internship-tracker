
import asyncio,json,time
from scraper import main as m
from scraper.scrapers.base_scraper import JobPosting
t=time.time()
p,stats,iss=asyncio.run(m.run_all_scrapers())
el=round(time.time()-t)
h=m.load_history(); mark=[JobPosting(title=j['title'],company=j['company'],url=j['url']) for j in json.load(open('/tmp/jobs.json'))]
u=m.deduplicate_within_run(m.final_filter(p))
h2=m.add_to_history(mark,dict(h)); new=m.filter_new_postings(u,h2)
m.create_excel(new,iss)
json.dump(dict(sec=el,stats=stats,issues=[(i.company,i.status,i.details[:200]) for i in iss],raw=len(p),unique=len(u),new_without_mark=len(m.filter_new_postings(u,h)),new=[(n.company,n.title,n.location,n.date_posted,n.url) for n in new],hist=[len(h),len(h2)]),open('/tmp/full.json','w'))
