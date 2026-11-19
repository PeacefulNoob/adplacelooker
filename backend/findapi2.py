import re
from cars import _get, _html, HEADERS
from curl_cffi import requests as cf
body=_html(_get("https://www.mobile.de/s/auto", referer="https://www.mobile.de/"))
srcs=re.findall(r'src=\"(https://static\.classistatic\.de/consumer-webapp-next/_next/static/chunks/[^\"]+\.js)\"', body)
found=set()
for src in srcs:
    t=_get(src, referer="https://www.mobile.de/").text
    if "api/search" not in t and "consumerNextBaseURL" not in t:
        continue
    for m in re.finditer(r".{0,60}api/search[^\"'`\s]*.{0,80}", t):
        found.add(m.group(0).replace("\n"," ")[:220])
    for m in re.finditer(r".{0,40}consumerNextBaseURL.{0,80}", t):
        found.add(m.group(0).replace("\n"," ")[:220])
print("FOUND")
for x in sorted(found):
    print(x); print("---")

# live try count + search with session cookies
s=cf.Session(impersonate="chrome131")
s.get("https://www.mobile.de/s/auto", headers={**HEADERS,"Referer":"https://www.mobile.de/"}, timeout=30)
q="vc=Car&dam=false&isSearchRequest=true&fe=EXPORT&ms=25200%3B54&p=12000%3A19000&fr=2017%3A"
for path in [
 "/api/search/count?"+q,
 "/api/search?"+q,
 "/api/search/srp?"+q,
 "/api/search/results?"+q,
 "/api/search/list?"+q,
]:
    url="https://www.mobile.de"+path
    r=s.get(url, headers={**HEADERS,"Accept":"application/json","Referer":"https://www.mobile.de/s/auto","X-Requested-With":"XMLHttpRequest"}, timeout=30)
    print(r.status_code, path.split("?")[0], r.headers.get("content-type"), r.text[:180].replace("\n"," "))
