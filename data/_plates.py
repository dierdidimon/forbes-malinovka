"""Поиск цен донат-номеров по всем редакциям/серверам + номера_база.md.
Использование: python3 _plates.py A666AA Z332TT ...   (или import lookup)
Номер нормализуется: кириллица -> латиница-двойник, верхний регистр."""
import json, re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, '..', '..', 'номера_база.md')
SOURCES = ['redaktsiya_18.json', 'server2_july.json', 'server3_july.json',
           'server4_july.json', 'redaktsiya_19.json',
           'server2_dec.json', 'server3_dec.json', 'server4_dec.json']
TR = str.maketrans('АВЕКМНОРСТУХ', 'ABEKMHOPCTYX')

def norm(p):
    return re.sub(r'\s', '', p.upper().translate(TR))

def build():
    idx = {}  # plate -> list of (source, owner, price)
    for f in SOURCES:
        path = os.path.join(HERE, f)
        if not os.path.exists(path): continue
        for p in json.load(open(path))['players']:
            for c in p.get('cars', []):
                if c.get('platePrice'):
                    idx.setdefault(norm(c['plate']), []).append((f, p['nick'], c['platePrice'], c['name']))
    if os.path.exists(MD):
        for line in open(MD, encoding='utf-8'):
            m = re.match(r'\|\s*([A-ZА-Я]\d{3}[A-ZА-Я]{2,3})\s*\|\s*([\d ]+)\s*\|', line)
            if m:  # табличная строка: | номер | донат₽ | forbes | коммент |
                idx.setdefault(norm(m.group(1)), []).append(('номера_база.md', '', int(m.group(2).replace(' ', '')) * 1000, line.strip()[:120]))
                continue
            for m in re.finditer(r'([A-ZА-Я]\d{3}[A-ZА-Я]{2})\s*[—\-–:=]+\s*([\d\s]+)\s*₽', line):
                rub = int(re.sub(r'\s', '', m.group(2)))
                price = rub * 1000 if rub < 100000 else rub
                idx.setdefault(norm(m.group(1)), []).append(('номера_база.md', '', price, line.strip()[:120]))
    return idx

def lookup(plates, idx=None):
    idx = idx or build()
    out = {}
    for pl in plates:
        hits = idx.get(norm(pl), [])
        prices = sorted({h[2] for h in hits})
        md = sorted({h[2] for h in hits if h[0] == 'номера_база.md'})
        # номера_база.md — источник истины (там уже разрешены старые конфликты с ред.18)
        price = md[0] if len(md) == 1 else (prices[0] if len(prices) == 1 else None)
        out[pl] = {'price': price, 'prices': prices, 'hits': hits, 'resolved': len(prices) > 1 and price is not None}
    return out

def features(pl):
    """Донат-признаки из протокола п.4 (для номеров, которых нет в базе)."""
    p = norm(pl); m = re.match(r'^([A-Z])(\d{3})([A-Z]{2,3})$', p)
    if not m: return []
    a, d, e = m.groups(); f = []
    if d.startswith('00'): f.append('00X')
    elif d[0] == '0' and d[1] == d[2]: f.append('0XX')
    elif d[1:] == '00': f.append('X00 круглые')
    if d in ('228', '887', '911', '777', '666'): f.append('мемное число '+d)
    if d[0] == d[1] == d[2]: f.append('тройные цифры')
    elif d[0] == d[2]: f.append('палиндром')
    if len(set(e)) == 1: f.append('двойные буквы в конце')
    if a == e[0] == e[1]: f.append('три одинаковые буквы')
    if a + e in ('BOP', 'AAA', 'AMP', 'OKO', 'OOM') or a + e == 'EKX': f.append('топ-буквы')  # ОМ — донат только как О…ОМ; КХ — только Е…КХ
    return f

if __name__ == '__main__':
    for pl, r in lookup(sys.argv[1:]).items():
        if not r['hits']:
            f = features(pl)
            print(f'{pl}: НЕТ В БАЗЕ — ⚠ донат? ({", ".join(f)}) — спросить' if f else f'{pl}: обычный')
        elif r['price'] is not None: print(f'{pl}: {r["price"]:,} ✓{" (по номера_база.md; было "+str(r["prices"])+")" if r["resolved"] else ""}  [{"; ".join(f"{h[0]} {h[1]}" for h in r["hits"] if h[1])}]')
        else:                        print(f'{pl}: ⚠ КОНФЛИКТ цен {r["prices"]} — {r["hits"]}')
