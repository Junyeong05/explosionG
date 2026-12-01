import hashlib, urllib.request, urllib.parse, time, json, os
UA={'User-Agent':'ArtStyleReferenceBot/1.0 (personal moodboard; low volume)'}
C = {
 'hokusai': ['Tsunami_by_hokusai_19th_century.jpg'],
 'kuniyoshi': ['Takiyasha_the_Witch_and_the_Skeleton_Spectre.jpg', 'Kuniyoshi_Utagawa,_The_ghost_of_Taira_Tomomori.jpg'],
 'tohaku': ['Hasegawa_Tohaku_-_Pine_Trees.jpg', 'Pine_Trees_(Hasegawa_Tohaku).jpg', 'Shorinzu_byobu_by_Hasegawa_Tohaku_(Tokyo_National_Museum).jpg'],
 'sotatsu': ['Fujin_Raijin-zu_by_Tawaraya_Sotatsu.jpg', 'Fujin-Raijin-zu_by_Tawaraya_Sotatsu_(Kennin-ji).jpg', 'Tawaraya_Sotatsu_-_Fujin_Raijin_zu.jpg', 'Fūjin_Raijin-zu_by_Tawaraya_Sōtatsu_(Kennin-ji).jpg'],
 'rembrandt': ['The_Night_Watch_-_HD.jpg', 'La_ronda_de_noche,_por_Rembrandt_van_Rijn.jpg'],
 'durer': ["Dürer's_Rhinoceros,_1515.jpg", 'The_Rhinoceros_(NGA_1964.8.697)_enhanced.png'],
 'mucha': ['Alfons_Mucha_-_1896_-_Zodiac.jpg', 'Alfons_Mucha_-_1896_-_Job.jpg'],
 'berry': ['Les_Très_Riches_Heures_du_duc_de_Berry_mars.jpg', 'Les_Très_Riches_Heures_du_duc_de_Berry_octobre.jpg'],
 'monet': ['Claude_Monet,_Impression,_soleil_levant.jpg'],
 'bruegel': ['The_Triumph_of_Death_by_Pieter_Bruegel_the_Elder.jpg', 'Pieter_Bruegel_the_Elder_-_The_Triumph_of_Death_-_WGA3473.jpg'],
 'qingming': ['Along_the_River_During_the_Qingming_Festival_(detail_of_original).jpg', 'Zhang_Zeduan_-_Along_the_River_During_the_Qingming_Festival_(full_scroll).jpg'],
 'jakhodo': ['Jakhodo_(Magpie_and_Tiger).jpg', 'Korean_folk_painting-Magpie_and_Tiger.jpg', 'Magpie_and_tiger.jpg'],
}
out = json.load(open('wiki.json')) if os.path.exists('wiki.json') else {}
for key, names in C.items():
    if key in out: continue
    for n in names:
        h = hashlib.md5(n.encode('utf-8')).hexdigest()
        q = urllib.parse.quote(n)
        for w in (500, 330):
            ext = '.png' if n.lower().endswith('.png') else ''
            u = f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{w}px-{q}' + ('.png' if n.lower().endswith('.tif') else '')
            try:
                data = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read()
                p = f'wiki/{key}.jpg'
                open(p, 'wb').write(data)
                out[key] = {'file': n, 'page': 'https://commons.wikimedia.org/wiki/File:' + q}
                print('ok', key, n, w, len(data))
                break
            except Exception as e:
                code = getattr(e, 'code', e)
                if code == 404: break
                print('x', key, n, w, code)
            time.sleep(2)
        if key in out: break
        time.sleep(2)
    if key not in out: print('MISS', key)
json.dump(out, open('wiki.json', 'w'), ensure_ascii=False, indent=1)
