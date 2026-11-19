from cars import HEADERS
from curl_cffi import requests as cf
s=cf.Session(impersonate="chrome131")
s.get("https://www.mobile.de/s/auto", headers={**HEADERS,"Referer":"https://www.mobile.de/"}, timeout=30)
q="vc=Car&dam=false&isSearchRequest=true&fe=EXPORT&ms=25200%3B54&p=12000%3A19000&fr=2017%3A&ml=%3A150000"
base="https://www.mobile.de/consumer/next"
hdr={**HEADERS,"Accept":"application/json, text/plain, */*","Referer":"https://www.mobile.de/s/auto","Origin":"https://www.mobile.de"}
for path in [
 "/api/search/count?"+q,
 "/api/search?"+q,
 "/api/search/srp?"+q,
 "/api/search/results?"+q,
 "/api/srp?"+q,
 "/api/search/ads?"+q,
]:
    url=base+path
    r=s.get(url, headers=hdr, timeout=30)
    print(r.status_code, path.split("?")[0], (r.headers.get("content-type") or "")[:40], r.text[:250].replace("\n"," "))

# also try with vi cookie as header
print("cookies", list(s.cookies.keys()) if hasattr(s.cookies,"keys") else s.cookies)
vi=None
try:
  vi=s.cookies.get("vi")
except Exception:
  for c in s.cookies.jar:
    if c.name=="vi": vi=c.value
print("vi", (vi or "")[:40])
if vi:
  hdr2=dict(hdr); hdr2["x-mobile-vi"]=vi; hdr2["Cookie"]=f"vi={vi}"
  r=s.get(base+"/api/search/count?"+q, headers=hdr2, timeout=30)
  print("with vi header", r.status_code, r.text[:200])
