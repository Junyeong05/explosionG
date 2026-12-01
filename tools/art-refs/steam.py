import json, time, urllib.request, sys, os
APPS = [2510710,1468810,2358720,1614440,2138710,632470,2334730,683320,256290,1205520,957960,924750,1794680,262060,587620,814380,2215430,779340,268910,219740,1145360,757310,1817230,1384160,646570,860950,367520,246420,960090,1677280,1142710,644930,323190,1455840,2239150,688420,287980,48000,1942280,1966900,1244090,588650,774361,653530,921570,311690,1092790,1283410,365360,1940340,1313140]
UA = {'User-Agent': 'ArtStyleReferenceBot/1.0 (personal moodboard; low volume)'}
out = json.load(open('steam.json')) if os.path.exists('steam.json') else {}
for a in APPS:
    if str(a) in out: continue
    try:
        r = urllib.request.urlopen(urllib.request.Request(f'https://store.steampowered.com/api/appdetails?appids={a}&filters=basic,screenshots,developers,release_date', headers=UA), timeout=20)
        d = json.load(r)[str(a)]
        if not d.get('success'): print('fail', a); out[str(a)] = None; continue
        dd = d['data']
        out[str(a)] = {'name': dd.get('name'), 'dev': dd.get('developers', []), 'date': (dd.get('release_date') or {}).get('date'),
                       'shots': [s['path_thumbnail'] for s in dd.get('screenshots', [])[:4]], 'header': dd.get('header_image')}
        print(a, out[str(a)]['name'], len(out[str(a)]['shots']))
    except Exception as e:
        print('err', a, e)
    time.sleep(1.2)
json.dump(out, open('steam.json', 'w'), ensure_ascii=False, indent=1)
