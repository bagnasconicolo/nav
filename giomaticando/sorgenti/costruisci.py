#!/usr/bin/env python3
"""Costruisce ../index.html da modello.html, dati.json, mano.json e img/. Serve solo Python 3."""
import base64, json, pathlib, sys

S = pathlib.Path(__file__).resolve().parent
dati = json.loads((S / 'dati.json').read_text('utf-8'))
mano = json.loads((S / 'mano.json').read_text('utf-8'))
video, errori, usati = dati['video'], [], set()


def immagine(p):
    f = S / p
    if not f.is_file():
        errori.append(f'manca il file {p}')
        return ''
    return 'data:image/webp;base64,' + base64.b64encode(f.read_bytes()).decode()


G, argomenti = [], set()
for m in dati['mondi']:
    T = []
    for a in m['argomenti']:
        did, pl = a['didattico'], a['playlist']
        if a['id'] in argomenti:
            errori.append(f"argomento ripetuto: {a['id']}")
        argomenti.add(a['id'])
        for nome, lista in (('didattico', did), ('playlist', pl)):
            if len(set(lista)) != len(lista):
                errori.append(f"{a['id']}: video ripetuto in '{nome}'")
        # prima i video della playlist, poi quelli presenti solo nell'ordine didattico
        ids = pl + [i for i in did if i not in pl]
        mancanti = [i for i in ids if i not in video]
        if mancanti:
            errori.append(f"{a['id']}: video senza scheda {mancanti}")
            continue
        usati.update(ids)
        t = {'k': a['id'], 'n': a['nome'], 'v': [[i, video[i]['titolo'], video[i]['durata']] for i in ids],
             'o': [ids.index(i) for i in did]}
        if len(ids) > len(pl):
            t['e'] = len(ids) - len(pl)
        for chiave, nome in (('m', 'mappe'), ('i', 'animazioni')):
            if a.get(nome):
                t[chiave] = [[r['nome'], r['url'], immagine(r['miniatura'])] for r in a[nome]]
        T.append(t)
    G.append({'k': m['id'], 'g': m['nome'], 't': T})

mondi = {m['id'] for m in dati['mondi']}
if {d['k'] for d in mano} != mondi:
    errori.append('mano.json e dati.json non hanno gli stessi mondi')
for d in mano:
    suoi = {i for m in dati['mondi'] if m['id'] == d['k'] for a in m['argomenti'] for i in a['didattico']}
    errori += [f"mano, {d['n']}: '{p}' porta a un video che non e' in quel mondo" for p, i in d['w'] if i not in suoi]
errori += [f'video mai usato: {i}' for i in video if i not in usati]
IMG = {i: [immagine(f'img/video/{i}.webp')] for i in video}
if errori:
    sys.exit('ERRORI, index.html non modificato:\n- ' + '\n- '.join(errori))

js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
h = (S / 'modello.html').read_text('utf-8')
for segno, valore in (('/*DATA*/', G), ('/*IMG*/', IMG), ('/*MANO*/', mano)):
    assert h.count(segno) == 1, segno
    h = h.replace(segno, js(valore))
(S.parent / 'index.html').write_text(h, 'utf-8')
risorse = [r for m in dati['mondi'] for a in m['argomenti'] for n in ('mappe', 'animazioni') for r in a.get(n, [])]
print(f'Fatto: {len(video)} video, {len(argomenti)} argomenti, {len(risorse)} mappe e animazioni, {len(h.encode()) // 1024} KB')
