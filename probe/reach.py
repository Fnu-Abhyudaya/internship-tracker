import requests,re
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
def g(u,**k):
    try:
        r=requests.get(u,headers=H,timeout=40,stream=k.get('head',False)); 
        if k.get('head'): print(r.status_code,r.headers.get('content-length'),r.headers.get('content-type'),u); r.close(); return
        print(r.status_code,len(r.text),u,'|',re.sub(r'\s+',' ',r.text[:k.get('n',300)])); return r.text
    except Exception as e: print('ERR',type(e).__name__,str(e)[:100],u)
t=g('https://www.dol.gov/agencies/eta/foreign-labor/performance',n=100)
if t: print(sorted(set(re.findall(r'href="([^"]*(?:LCA|PERM)[^"]*\.xlsx)"',t)))[:60])
B='https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/'
for f in ['LCA_Disclosure_Data_FY2026_Q4.xlsx','LCA_Disclosure_Data_FY2026_Q3.xlsx','LCA_Disclosure_Data_FY2026_Q2.xlsx','LCA_Disclosure_Data_FY2026_Q1.xlsx','LCA_Disclosure_Data_FY2025_Q4.xlsx','LCA_Disclosure_Data_FY2025_Q3.xlsx','LCA_Disclosure_Data_FY2025_Q2.xlsx','LCA_Disclosure_Data_FY2025_Q1.xlsx','LCA_Disclosure_Data_FY2024_Q4.xlsx','PERM_Disclosure_Data_FY2025_Q4.xlsx','PERM_Disclosure_Data_FY2025.xlsx','PERM_Disclosure_Data_FY2024_Q4.xlsx']: g(B+f,head=True)
g('https://autocomplete.clearbit.com/v1/companies/suggest?query=marvell%20semiconductor')
g('https://api.brandfetch.io/v2/search/marvell')
g('https://www.wikidata.org/w/api.php?action=wbsearchentities&search=Marvell&language=en&format=json')
