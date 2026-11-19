import re
from cars import _get, _html
body=_html(_get("https://www.mobile.de/s/auto", referer="https://www.mobile.de/"))
srcs=re.findall(r'src=\"(https://static\.classistatic\.de/consumer-webapp-next/_next/static/chunks/[^\"]+\.js)\"', body)
# also load all referenced chunks from build manifests? stick to page chunks
keys=["/api/","consumerNextBaseURL","fetchItems","searchItems","getAds","loadAds","srpItems","search/results","search/list","vehicleAds"]
hits=[]
for src in srcs:
    t=_get(src, referer="https://www.mobile.de/").text
    name=src.split("/")[-1]
    if "/api/" not in t and "consumerNext" not in t:
        continue
    apis=set(re.findall(r"/api/[a-zA-Z0-9_./-]+", t))
    if apis:
        hits.append((name, sorted(apis)))
for name, apis in hits:
    print(name, apis)

# Try known mobile public search JSON historically
from cars import HEADERS
from curl_cffi import requests as cf
s=cf.Session(impersonate="chrome131")
s.get("https://www.mobile.de/s/auto", headers={**HEADERS,"Referer":"https://www.mobile.de/"}, timeout=30)
candidates=[
 "https://www.mobile.de/consumer/next/api/search/count?vc=Car&ms=25200%3B54&fe=EXPORT&p=12000%3A19000&fr=2017%3A&dam=false&isSearchRequest=true",
 "https://www.mobile.de/fahrzeuge/search.json?ms=25200;54&fe=EXPORT&p=12000:19000&fr=2017:&vc=Car&isSearchRequest=true",
 "https://suchen.mobile.de/fahrzeuge/search.json?ms=25200;54&fe=EXPORT&p=12000:19000&fr=2017:&vc=Car&isSearchRequest=true",
 "https://www.mobile.de/api/search/count?vc=Car&ms=25200%3B54&fe=EXPORT&p=12000%3A19000&fr=2017%3A&dam=false",
]
hdr={**HEADERS,"Accept":"application/json","Referer":"https://www.mobile.de/s/auto"}
for u in candidates:
    r=s.get(u, headers=hdr, timeout=20)
    print(r.status_code, u.split("?")[0][-40:], r.text[:120].replace("\n"," "))
