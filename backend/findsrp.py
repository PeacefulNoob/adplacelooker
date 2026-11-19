import re
from cars import _get, _html
body=_html(_get("https://www.mobile.de/s/auto", referer="https://www.mobile.de/"))
srcs=re.findall(r'src=\"(https://static\.classistatic\.de/consumer-webapp-next/_next/static/chunks/[^\"]+\.js)\"', body)
found=set()
for src in srcs:
    t=_get(src, referer="https://www.mobile.de/").text
    if "suchen.mobile.de" not in t and "search.html" not in t and "isSearchRequest" not in t:
        continue
    for pat in ["suchen.mobile.de", "search.html", "isSearchRequest", "ref=dsp", "ref=srp", "/s/auto"]:
        if pat in t:
            for m in re.finditer(re.escape(pat), t):
                if len(found)>40: break
                i=m.start(); found.add((src.split("/")[-1], pat, t[max(0,i-70):i+120].replace("\n"," ")))
for item in sorted(found, key=lambda x: x[1])[:50]:
    print(item[0], "|", item[1], "|", item[2][:180])
    print("---")
