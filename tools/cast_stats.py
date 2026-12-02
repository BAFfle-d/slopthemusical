#!/usr/bin/env python3
"""Count each character's speaking/singing cues and find their debut scene
from the scene pages in scenes/. Rerun after adding a scene page:

    python3 tools/cast_stats.py            # print the table
    python3 tools/cast_stats.py --write    # also update index.html

A "line" is one cue: a dialogue cue (<p class="cue">) or a sung cue
(<span class="lyric-cue">). A cue naming two people (JIM AND BART) counts
for both; ALL / ENSEMBLE-style group cues count for no one. Uncued lyric
blocks and dialogue that continues after a stage direction belong to the
cue above them and are not counted again.
"""
import re, sys, glob, os, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALIASES = {
    'MIA': 'Mia', 'G': 'G', 'QUINN': 'Quinn', 'KIMMY': 'Kimmy', 'CLAUDIA': 'Claudia',
    'RON': 'Ron', 'KAREN': 'Karen', 'CHAD': 'Chad', 'JIM': 'Jim', 'BART': 'Bart',
    'LE CHAT': 'Mme. LeChat', 'LECHAT': 'Mme. LeChat', 'MME. LECHAT': 'Mme. LeChat', 'MME. LE CHAT': 'Mme. LeChat', 'MADAME LE CHAT': 'Mme. LeChat',
    'ZIN': 'Zin', 'DAISY': 'Daisy', 'LLAMA': 'The Llama', 'THE LLAMA': 'The Llama',
    'NARRATOR': 'The LLM Narrator', 'LLM NARRATOR': 'The LLM Narrator',
}
GROUP = {'ALL', 'ENSEMBLE', 'COMPANY', 'CHORUS', 'FULL CAST'}
# words that show a character on stage in a stage direction, for non-speaking debuts
PRESENCE = {'The Llama': r'\bLLAMA\b', 'Daisy': r'\bDAISY\b', 'Zin': r'\bZIN\b'}

def scene_files():
    fs = sorted(glob.glob(os.path.join(ROOT, 'scenes', '[0-9][0-9]-*.html')))
    out = {}
    for f in fs:
        num = os.path.basename(f)[:2]
        if os.path.basename(f) == '11-the-agent.html':  # old page, redirected to 11-the-swim
            continue
        out[num] = f
    return [out[k] for k in sorted(out)]

def names_in(cue):
    full = re.sub(r'\(.*?\)', '', html.unescape(cue).upper()).strip()
    segments = [x.strip() for x in re.split(r'\s+[—-]\s+', full)]
    for seg in segments:  # usually NAME — SECTION; sometimes SONG TITLE — NAME
        if seg in GROUP:
            return [], seg
        found = []
        for p in re.split(r'\s+(?:AND|&)\s+|,\s*', seg):
            p = p.strip()
            if p in ALIASES:
                found.append(ALIASES[p])
        if found:
            return found, seg
    return [], segments[0]

def main():
    lines, debut, unknown, scenes = {}, {}, {}, []
    for f in scene_files():
        src = open(f, encoding='utf-8').read()
        art = re.search(r'<article class="script">(.*?)</article>', src, re.S)
        if not art:
            continue
        art = art.group(1)
        num = os.path.basename(f)[:2]
        title = re.search(r'<h1>(.*?)<', src).group(1)
        label = f'{num} {html.unescape(title)}'
        scenes.append(label)
        cues = re.findall(r'<p class="cue">(.*?)</p>|<(?:span|p) class="lyric-cue">(.*?)</(?:span|p)>', art)
        for a, b in cues:
            who, raw = names_in(a or b)
            if not who and raw not in GROUP:
                unknown[raw] = unknown.get(raw, 0) + 1
            for w in who:
                lines[w] = lines.get(w, 0) + 1
                debut.setdefault(w, label)
        for who, pat in PRESENCE.items():
            if who not in debut:
                dirs = ' '.join(re.findall(r'<p class="stage-dir">(.*?)</p>', art, re.S))
                if re.search(pat, dirs):
                    debut[who] = label
    return lines, debut, unknown, scenes

def write(lines, debut, through):
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    def rep(m):
        who_html = m.group(1)
        name = html.unescape(re.sub(r'<span class="(?:tag|stats)">.*?</span>', '', who_html)).strip()
        base = re.sub(r'<span class="stats">.*?</span>', '', who_html)
        if name not in debut and name not in lines:
            return f'<span class="who">{base}</span>'
        bits = []
        if name in debut:
            bits.append('Debut: ' + html.escape(debut[name]))
        n = lines.get(name, 0)
        bits.append(f'{n} line' + ('' if n == 1 else 's'))
        return f'<span class="who">{base}<span class="stats">{" &middot; ".join(bits)}</span></span>'
    s2 = re.sub(r'<span class="who">((?:[^<]|<span class="(?:tag|stats)">[^<]*</span>)*)</span>(?=<span class="what">)', rep, s)
    s2 = re.sub(r'<p class="dp-note">.*?</p>', f'<p class="dp-note">Line counts through scene {through}.</p>', s2)
    open(p, 'w', encoding='utf-8').write(s2)

if __name__ == '__main__':
    lines, debut, unknown, scenes = main()
    for w in sorted(set(lines) | set(debut), key=lambda k: -lines.get(k, 0)):
        print(f'{w:18} {lines.get(w, 0):4}  debut {debut.get(w, "-")}')
    print('scenes counted:', ', '.join(scenes))
    if unknown:
        print('cues not matched to a character:', unknown)
    if '--write' in sys.argv:
        write(lines, debut, scenes[-1].split(' ', 1)[0] if scenes else '?')
