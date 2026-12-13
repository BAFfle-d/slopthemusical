#!/usr/bin/env python3
"""Give every static sub-page (FAQ, Credits, Acknowledgements, scenes) the same nav:
fishbowl mark + SLOP / The Musical, and the same links. Home page and blog pages
are handled separately (index.html by hand, blog by tools/blog/build.py)."""
import glob, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHORTS = 'https://www.youtube.com/@slopthemusical/shorts'
NAV = f'''<nav class="nav"><div class="nav-inner">
<a class="brand" href="/"><img src="/images/brand/fishbowl-64.png" width="32" height="32" alt="">SLOP<span class="brand-sub">The Musical</span></a>
<span class="spacer"></span>
<a class="nl" href="/#listen">Listen</a>
<a class="nl" href="/#script">Script &amp; Music</a>
<a class="nl" href="/#fm-cast">Characters</a>
<a class="nl" href="/blog">Blog</a>
<a class="nl" href="{SHORTS}" target="_blank" rel="noopener">Clips</a>
<a class="nl" href="/credits">Credits</a>
<a class="nl" href="/#contact">Contact</a>
<a class="nl nav-faq" href="/faq">FAQ</a>
</div></nav>'''
CSS = ('<style id="brand-nav">.nav-inner{flex-wrap:wrap}'
       '.nav .brand{display:inline-flex;align-items:center;gap:.5rem;font-size:1.15rem}'
       '.nav .brand img{width:32px;height:32px;border-radius:0;margin:0}'
       '.nav .brand .brand-sub{font-size:.6em;color:var(--yellow);letter-spacing:.18em;text-transform:uppercase;align-self:flex-end;margin-bottom:.3em}'
       '@media(max-width:420px){.nav .brand .brand-sub{display:none}}</style>')
ICONS = ('<link rel="icon" type="image/png" sizes="32x32" href="/images/brand/favicon-32.png">\n'
         '<link rel="icon" type="image/png" sizes="192x192" href="/favicon.png">\n'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')
FOOT_LINK = f'<a href="{SHORTS}" target="_blank" rel="noopener">Clips on YouTube</a>\n'

def fix(path):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'<nav class="nav">.*?</nav>', NAV, s, count=1, flags=re.S)
    s = re.sub(r'<link rel="icon"[^>]*>(\n<link rel="icon"[^>]*>)?(\n<link rel="apple-touch-icon"[^>]*>)?', ICONS, s, count=1)
    if 'id="brand-nav"' not in s:
        s = s.replace('</head>', CSS + '\n</head>', 1)
    if 'Clips on YouTube' not in s:
        s = re.sub(r'(<footer>.*?<a href="(?:\./|\.\./|/)">Home</a>\n(?:<a href="/blog">Blog</a>\n)?)', lambda m: m.group(1) + FOOT_LINK, s, count=1, flags=re.S)
    open(path, 'w', encoding='utf-8').write(s)

if __name__ == '__main__':
    files = [os.path.join(ROOT, f) for f in ('faq.html', 'credits.html', 'acknowledgements.html')]
    files += sorted(glob.glob(os.path.join(ROOT, 'scenes', '*.html')))
    for f in files:
        fix(f)
    print('nav updated on', len(files), 'pages')
