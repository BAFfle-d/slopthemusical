#!/usr/bin/env python3
"""Build the SLOP blog from tools/blog/posts.json + tools/blog/posts/<slug>.html.

Posts whose date is later than today (US Eastern) are left out until that day.
Posts marked "hold": true in posts.json are left out whatever their date.

Writes:
  blog/<slug>.html        one page per post (served at /blog/<slug>)
  blog/index.html         the blog page with search (served at /blog)
  blog/feed.xml           RSS feed
  api/_slugs.json         allowed slugs for the like counter
  llms.txt                plain-text map of the site for AI answer engines
and updates, between BLOG markers:
  index.html              home page "From the blog" block (newest two posts)
  sitemap.xml             blog URLs

To add a post: put its body in posts/<slug>.html, add its entry to posts.json,
run  python3 tools/blog/build.py  from the repo root, commit.
"""
import html, json, math, os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://slopthemusical.com'
SHARE_IMG = SITE + '/images/logo/slop-share.png'
SHORTS = 'https://www.youtube.com/@slopthemusical/shorts'
CHANNEL = 'https://www.youtube.com/@slopthemusical'

# Comments run on giscus (GitHub Discussions). Fill CATEGORY_ID once
# Discussions is on in the repo and the giscus app is installed; until then
# the comments box shows a short "opening soon" line instead.
GISCUS = {
    'repo': 'BAFfle-d/slopthemusical',
    'repo_id': 'R_kgDOUtfoaw',
    'category': 'Announcements',
    'category_id': 'DIC_kwDOUtfoa84DNVXo',
}

PUBLISHER = {"@type": "Organization", "name": "SLOP: The Musical", "url": "https://slopthemusical.com",
             "logo": "https://slopthemusical.com/images/brand/fishbowl-128.png",
             "sameAs": ["https://www.youtube.com/@slopthemusical"]}

AUTHOR = {"@type": "Person", "name": "Barry Floore", "alternateName": "b. Floore",
          "url": "https://bfloore.online",
          "sameAs": ["https://x.com/bfloore_online", "https://resume.bfloore.online"]}

esc = lambda s: html.escape(s, quote=True)


def load():
    posts = json.load(open(os.path.join(HERE, 'posts.json'), encoding='utf-8'))
    for p in posts:
        p['body'] = open(os.path.join(HERE, 'posts', p['slug'] + '.html'), encoding='utf-8').read().strip()
        text = re.sub(r'<[^>]+>', ' ', p['body'])
        p['text'] = re.sub(r'\s+', ' ', html.unescape(text)).strip()
        p['words'] = len(p['text'].split())
        p['minutes'] = max(1, math.ceil(p['words'] / 230))
        p['url'] = SITE + '/blog/' + p['slug']
        p['path'] = '/blog/' + p['slug']
        p['nice_date'] = datetime.strptime(p['date'], '%Y-%m-%d').strftime('%b %-d, %Y')
    posts.sort(key=lambda p: p['order'], reverse=True)
    # Scheduled posts: a post goes live on its date (US Eastern). The daily
    # GitHub Action (.github/workflows/blog-schedule.yml) reruns this build,
    # so a post appears the morning of its date with no PR to merge.
    today = os.environ.get('BLOG_TODAY') or datetime.now(ZoneInfo('America/New_York')).strftime('%Y-%m-%d')
    # Held posts ("hold": true in posts.json) stay off the site whatever their
    # date, until the flag is removed. Barry releases them himself.
    held = [p for p in posts if p.get('hold')]
    for p in held:
        print('held', p['date'], p['slug'])
    posts = [p for p in posts if not p.get('hold')]
    live = [p for p in posts if p['date'] <= today]
    waiting = [p for p in posts if p['date'] > today]
    for p in sorted(waiting, key=lambda p: p['order']):
        print('scheduled', p['date'], p['slug'])
    return live


CSS = r"""
:root{--ink:#070d1f;--ink-2:#0b1530;--navy:#0f3e80;--cyan:#0ceff5;--orange:#ff5800;--orange-soft:#ff7a1a;--yellow:#ffc72c;--pink:#fb6ec2;--paper:#fff3e5;--paper-dim:rgba(255,243,229,.72);--paper-faint:rgba(255,243,229,.45);--line:rgba(255,243,229,.16)}
*{margin:0;padding:0;box-sizing:border-box}
html{scroll-behavior:smooth}
body{background:var(--ink);color:var(--paper);font-family:'Nunito',system-ui,sans-serif;font-size:1.08rem;line-height:1.75;-webkit-font-smoothing:antialiased;overflow-x:hidden}
::selection{background:var(--orange);color:var(--ink)}
a{color:var(--cyan)}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--cyan);outline-offset:3px}
.wrap{max-width:1060px;margin:0 auto;padding:0 clamp(1.1rem,4vw,2.4rem)}
.nav{position:sticky;top:0;z-index:50;background:rgba(7,13,31,.86);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
.nav-inner{max-width:1060px;margin:0 auto;display:flex;align-items:center;gap:1rem;padding:.7rem clamp(1.1rem,4vw,2.4rem);flex-wrap:wrap}
.nav .brand{font-family:'Bungee',cursive;font-size:1.15rem;letter-spacing:.03em;color:var(--paper);text-decoration:none;display:inline-flex;align-items:center;gap:.5rem}
.nav .brand img{width:32px;height:32px}
.nav .brand .brand-sub{font-size:.6em;color:var(--yellow);letter-spacing:.18em;text-transform:uppercase;align-self:flex-end;margin-bottom:.3em}
@media(max-width:420px){.nav .brand .brand-sub{display:none}}
.clips{display:inline-flex;align-items:center;gap:.5rem;margin-top:1.1rem;font-family:'Space Mono',monospace;font-size:.8rem;letter-spacing:.08em;text-decoration:none;color:var(--ink);background:var(--yellow);border-radius:999px;padding:.45rem 1rem;font-weight:700}
.clips:hover{background:var(--orange);color:var(--ink)}
.nav .spacer{flex:1}
.nav a.nl{color:var(--paper-dim);text-decoration:none;font-size:.92rem;font-weight:700}
.nav a.nl:hover,.nav a.nl[aria-current]{color:var(--cyan)}
.nav a.nav-faq{background:var(--orange);color:var(--ink);padding:.35rem .95rem;border-radius:999px;font-family:'Space Mono',monospace;font-size:.78rem;letter-spacing:.12em;text-transform:uppercase}
.nav a.nav-faq:hover{background:var(--orange-soft);color:var(--ink)}
.scene-head{padding:clamp(2.6rem,7vw,4.6rem) 0 1.8rem;border-bottom:1px solid var(--line);
 background:radial-gradient(60% 120% at 85% -10%,rgba(12,239,245,.12),transparent 60%),radial-gradient(55% 110% at 8% 0%,rgba(255,88,0,.14),transparent 62%),var(--ink)}
.kicker{font-family:'Space Mono',monospace;font-size:.82rem;letter-spacing:.22em;text-transform:uppercase;color:var(--orange-soft);margin-bottom:.9rem}
.kicker a{color:inherit;text-decoration:none}.kicker a:hover{color:var(--cyan)}
h1{font-family:'Bungee',cursive;font-weight:400;font-size:clamp(1.8rem,5vw,3.1rem);line-height:1.1;letter-spacing:.01em;margin-bottom:.8rem;max-width:22em}
h1 .accent{color:var(--orange)}
.lede{font-size:clamp(1.05rem,2.4vw,1.25rem);color:var(--paper-dim);font-weight:700;max-width:44rem}
.post-meta{font-family:'Space Mono',monospace;font-size:.8rem;letter-spacing:.06em;color:var(--paper-faint);display:flex;flex-wrap:wrap;gap:.3rem .9rem;margin-top:.4rem}
.post-meta strong{color:var(--paper-dim);font-weight:700}
.post-note{margin-top:.6rem;color:var(--paper-dim);font-style:italic}
/* article */
.post{padding:2.4rem 0 1rem}
.prose{max-width:44rem}
.prose>*+*{margin-top:1.1rem}
.prose h2{font-family:'Nunito',sans-serif;font-weight:800;font-size:clamp(1.35rem,3.2vw,1.75rem);line-height:1.25;margin-top:2.8rem;padding-top:1.1rem;border-top:1px solid var(--line);scroll-margin-top:5rem}
.prose h2::before{content:"";display:block;width:2.4rem;height:4px;border-radius:4px;background:var(--orange);margin-bottom:.9rem}
.prose h3{font-weight:800;font-size:1.15rem;color:var(--yellow);margin-top:2rem;scroll-margin-top:5rem}
.prose ul,.prose ol{padding-left:1.4rem}
.prose li+li{margin-top:.55rem}
.prose li::marker{color:var(--orange)}
.prose strong{color:var(--paper)}
.prose blockquote{background:rgba(12,239,245,.05);border-left:3px solid var(--cyan);border-radius:0 12px 12px 0;padding:.9rem 1.2rem;color:var(--paper)}
.prose blockquote.lyric-quote{font-style:italic}
.toc{font-size:.98rem;color:var(--paper-dim);border:1px solid var(--line);border-radius:14px;padding:.9rem 1.1rem}
.toc a{white-space:nowrap}
.table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
table.latin{border-collapse:collapse;width:100%;min-width:34rem;font-size:.96rem}
.latin th{font-family:'Space Mono',monospace;font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;color:var(--orange-soft);text-align:left;padding:.55rem .7rem;border-bottom:1px solid var(--line);vertical-align:bottom}
.latin td{padding:.6rem .7rem;border-bottom:1px solid var(--line);color:var(--paper-dim);vertical-align:top}
.latin td:first-child{color:var(--paper);font-weight:700}
/* likes, share, comments */
.engage{max-width:44rem;margin:3rem 0 0;padding:1.4rem 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:.8rem 1.2rem;align-items:center}
.like-btn{display:inline-flex;align-items:center;gap:.55rem;font:800 .95rem 'Nunito',sans-serif;background:none;color:var(--paper);border:1px solid var(--line);border-radius:999px;padding:.5rem 1.05rem;cursor:pointer;transition:border-color .2s,background .2s}
.like-btn svg{width:1.15rem;height:1.15rem;fill:none;stroke:var(--pink);stroke-width:2}
.like-btn:hover{border-color:var(--pink)}
.like-btn[aria-pressed="true"]{background:rgba(251,110,194,.14);border-color:var(--pink)}
.like-btn[aria-pressed="true"] svg{fill:var(--pink)}
.like-count{font-family:'Space Mono',monospace;font-size:.85rem;color:var(--paper-dim)}
.share{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center}
.share .lbl{font-family:'Space Mono',monospace;font-size:.72rem;letter-spacing:.18em;text-transform:uppercase;color:var(--paper-faint);margin-right:.2rem}
.share a,.share button{font-family:'Space Mono',monospace;font-size:.74rem;letter-spacing:.06em;padding:.35rem .75rem;border:1px solid var(--line);border-radius:999px;color:var(--paper-dim);text-decoration:none;background:none;cursor:pointer}
.share a:hover,.share button:hover{border-color:var(--cyan);color:var(--cyan)}
.comments{max-width:44rem;padding:2.2rem 0 1rem}
.comments h2,.more h2{font-family:'Bungee',cursive;font-weight:400;font-size:clamp(1.2rem,3vw,1.6rem);margin-bottom:.6rem}
.comments .note{color:var(--paper-faint);font-size:.95rem}
.more{padding:2.2rem 0 3.4rem}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:1rem;margin-top:1rem}
.card{display:block;text-decoration:none;color:var(--paper);border:1px solid var(--line);border-radius:16px;padding:1.1rem 1.2rem;transition:border-color .25s,transform .25s;background:rgba(255,243,229,.02)}
.card:hover{border-color:var(--orange);transform:translateY(-2px)}
.card .d{font-family:'Space Mono',monospace;font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:var(--paper-faint)}
.card .t{display:block;font-weight:800;font-size:1.12rem;line-height:1.3;margin:.35rem 0 .45rem}
.card .x{display:block;color:var(--paper-dim);font-size:.95rem;line-height:1.55}
.related{margin-top:1.4rem;color:var(--paper-dim);font-size:.95rem}
/* blog index */
.search{margin-top:1.4rem;max-width:34rem;position:relative}
.search input{width:100%;font:600 1rem 'Nunito',sans-serif;color:var(--paper);background:rgba(255,243,229,.05);border:1px solid var(--line);border-radius:999px;padding:.75rem 1.2rem}
.search input::placeholder{color:var(--paper-faint)}
.search input:focus{border-color:var(--cyan);outline:none}
.post-list{list-style:none;padding:2rem 0 3.4rem;display:grid;gap:1rem}
.post-list .card{padding:1.3rem 1.4rem}
.post-list .t{font-size:1.3rem}
.empty{color:var(--paper-dim);padding:1rem 0 3rem}
footer{border-top:1px solid var(--line);padding:2rem 0 3rem;color:var(--paper-faint);font-size:.9rem}
footer .wrap{display:flex;gap:1.2rem;flex-wrap:wrap;justify-content:space-between;align-items:center}
footer a{color:var(--paper-dim);text-decoration:none}
footer a:hover{color:var(--cyan)}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link href="https://fonts.googleapis.com/css2?family=Bungee&family=Nunito:ital,wght@0,400;0,600;0,700;0,800;1,400&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">')


def head(title, desc, canonical, og_type, ld, extra=''):
    ld_html = '\n'.join('<script type="application/ld+json">%s</script>' % json.dumps(o, ensure_ascii=False, indent=1) for o in ld)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta name="author" content="Barry Floore">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="application/rss+xml" title="SLOP: The Musical blog" href="{SITE}/blog/feed.xml">
<meta property="og:site_name" content="SLOP: The Musical">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SHARE_IMG}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@bfloore_online">
<meta name="twitter:creator" content="@bfloore_online">
<meta name="twitter:image" content="{SHARE_IMG}">
{extra}<link rel="icon" type="image/png" sizes="32x32" href="/images/brand/favicon-32.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
{FONTS}
<style>{CSS}</style>
{ld_html}
<script defer src="/_vercel/insights/script.js"></script><script defer src="/_vercel/speed-insights/script.js"></script></head>
<body>
"""


def nav(current=''):
    cur = lambda k: ' aria-current="page"' if k == current else ''
    return f"""<nav class="nav"><div class="nav-inner">
<a class="brand" href="/"><img src="/images/brand/fishbowl-64.png" width="32" height="32" alt="">SLOP<span class="brand-sub">The Musical</span></a>
<span class="spacer"></span>
<a class="nl" href="/#listen">Listen</a>
<a class="nl" href="/#script">Script &amp; Music</a>
<a class="nl" href="/#fm-cast">Characters</a>
<a class="nl" href="/blog"{cur('blog')}>Blog</a>
<a class="nl" href="{SHORTS}" target="_blank" rel="noopener">Clips</a>
<a class="nl" href="/credits">Credits</a>
<a class="nl" href="/#contact">Contact</a>
<a class="nl nav-faq" href="/faq">FAQ</a>
</div></nav>
"""


FOOTER = f"""<footer><div class="wrap">
<p><strong>SLOP: The Musical</strong>, conceived, written &amp; assembled by <strong>Barry Floore</strong>, with co-writing contributions from the language models credited on the <a href="/credits">Credits</a> page. <span style="font-family:'Space Mono',monospace">© Barry Floore · All rights reserved</span></p>
<div style="display:flex;gap:1.1rem;flex-wrap:wrap">
<a href="/">Home</a>
<a href="/blog">Blog</a>
<a href="{SHORTS}" target="_blank" rel="noopener">Clips on YouTube</a>
<a href="/faq">FAQ</a>
<a href="/credits">Credits</a>
<a href="/acknowledgements">Acknowledgements</a>
<a href="/blog/feed.xml">RSS</a>
<a href="https://www.youtube.com/@bfloore_online" target="_blank" rel="noopener">YouTube</a>
<a href="https://soundcloud.com/bflooreonline" target="_blank" rel="noopener">SoundCloud</a>
<a href="https://www.tiktok.com/@b_floore" target="_blank" rel="noopener">TikTok</a>
<a href="https://x.com/bfloore_online" target="_blank" rel="noopener">X</a>
</div></div></footer>
"""


def card(p, tag='a'):
    return (f'<a class="card" href="{p["path"]}"><span class="d">{p["nice_date"]} · {p["minutes"]} min read</span>'
            f'<span class="t">{esc(p["headline"])}</span><span class="x">{esc(p["description"])}</span></a>')


HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.4C1.4 7.6 3.6 4 7.2 4c2 0 3.6 1.1 4.8 2.8C13.2 5.1 14.8 4 16.8 4c3.6 0 5.8 3.6 4.5 7.1-1.8 4.8-9.3 9.4-9.3 9.4z"/></svg>'


def engage(p):
    u = p['url']
    from urllib.parse import quote
    t = quote(p['headline'])
    uq = quote(u, safe='')
    return f"""<div class="engage" data-slug="{p['slug']}">
<button type="button" class="like-btn" aria-pressed="false" id="likeBtn">{HEART}<span class="like-label">Like</span><span class="like-count" id="likeCount" aria-live="polite"></span></button>
<div class="share" aria-label="Share this post">
<span class="lbl">Share</span>
<button type="button" id="nativeShare" hidden>Share…</button>
<a href="https://x.com/intent/post?text={t}&amp;url={uq}&amp;via=bfloore_online" target="_blank" rel="noopener">X</a>
<a href="https://www.facebook.com/sharer/sharer.php?u={uq}" target="_blank" rel="noopener">Facebook</a>
<a href="https://www.linkedin.com/sharing/share-offsite/?url={uq}" target="_blank" rel="noopener">LinkedIn</a>
<a href="https://www.threads.net/intent/post?text={t}%20{uq}" target="_blank" rel="noopener">Threads</a>
<a href="https://bsky.app/intent/compose?text={t}%20{uq}" target="_blank" rel="noopener">Bluesky</a>
<a href="mailto:?subject={t}&amp;body={uq}">Email</a>
<button type="button" id="copyLink" data-url="{u}">Copy link</button>
</div>
</div>"""


def comments():
    g = GISCUS
    if g['category_id']:
        inner = (f'<script src="https://giscus.app/client.js" data-repo="{g["repo"]}" data-repo-id="{g["repo_id"]}" '
                 f'data-category="{g["category"]}" data-category-id="{g["category_id"]}" data-mapping="pathname" '
                 'data-strict="1" data-reactions-enabled="0" data-emit-metadata="0" data-input-position="top" '
                 'data-theme="transparent_dark" data-lang="en" data-loading="lazy" crossorigin="anonymous" async></script>')
    else:
        inner = '<p class="note">Comments open soon.</p>'
    return f'<section class="comments" id="comments"><h2>Comments</h2>\n{inner}\n</section>'


ENGAGE_JS = r"""<script>
(function(){
var box=document.querySelector('.engage');if(!box)return;var slug=box.getAttribute('data-slug');
var btn=document.getElementById('likeBtn'),cnt=document.getElementById('likeCount'),key='slop-like:'+slug;
var liked=localStorage.getItem(key)==='1';
function show(n){if(typeof n==='number'&&n>=0){cnt.textContent=n;}}
function paint(){btn.setAttribute('aria-pressed',liked?'true':'false');btn.querySelector('.like-label').textContent=liked?'Liked':'Like';}
paint();
fetch('/api/like?slug='+encodeURIComponent(slug)).then(function(r){return r.ok?r.json():null}).then(function(d){if(d)show(d.count)}).catch(function(){});
btn.addEventListener('click',function(){
 liked=!liked;localStorage.setItem(key,liked?'1':'0');paint();
 var n=parseInt(cnt.textContent,10);if(!isNaN(n))show(Math.max(0,n+(liked?1:-1)));
 fetch('/api/like?slug='+encodeURIComponent(slug)+'&action='+(liked?'like':'unlike'),{method:'POST'})
  .then(function(r){return r.ok?r.json():null}).then(function(d){if(d)show(d.count)}).catch(function(){});
});
var c=document.getElementById('copyLink');
c.addEventListener('click',function(){var u=c.getAttribute('data-url');
 (navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).then(function(){c.textContent='Copied';setTimeout(function(){c.textContent='Copy link'},1800)},function(){prompt('Copy this link',u)});});
var ns=document.getElementById('nativeShare');
if(navigator.share){ns.hidden=false;ns.addEventListener('click',function(){navigator.share({title:document.title,url:c.getAttribute('data-url')}).catch(function(){})});}
})();
</script>"""


def post_page(p, posts):
    others = [o for o in posts if o['slug'] != p['slug']][:3]
    ld = []
    for o in p['schema']:
        o = json.loads(json.dumps(o))
        if o.get('@type') == 'BlogPosting':
            o['publisher'] = PUBLISHER
            o.update({'url': p['url'], 'image': SHARE_IMG, 'inLanguage': o.get('inLanguage', 'en-US'),
                      'keywords': p['keywords'], 'wordCount': p['words'],
                      'isPartOf': {'@type': 'Blog', 'name': 'SLOP: The Musical blog', 'url': SITE + '/blog'}})
            o.setdefault('articleSection', p['section'])
            o.setdefault('about', {'@type': 'CreativeWork', 'name': 'SLOP: The Musical', 'url': SITE + '/'})
        ld.append(o)
    ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "SLOP: The Musical", "item": SITE + '/'},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + '/blog'},
        {"@type": "ListItem", "position": 3, "name": p['headline'], "item": p['url']}]})
    extra = (f'<meta property="og:title" content="{esc(p["headline"])}">\n'
             f'<meta property="og:description" content="{esc(p["description"])}">\n'
             f'<meta name="twitter:title" content="{esc(p["headline"])}">\n'
             f'<meta name="twitter:description" content="{esc(p["description"])}">\n'
             f'<meta property="article:published_time" content="{p["date"]}">\n'
             f'<meta property="article:modified_time" content="{p.get("modified", p["date"])}">\n'
             f'<meta property="article:author" content="https://bfloore.online">\n'
             f'<meta property="article:section" content="{esc(p["section"])}">\n'
             + ''.join(f'<meta property="article:tag" content="{esc(k)}">\n' for k in p['keywords'][:6]))
    note = f'<p class="post-note">{esc(p["byline_note"])}</p>' if p.get('byline_note') else ''
    rel = ''
    if p.get('related_scenes'):
        rel = '<p class="related">From the script: ' + ' · '.join(f'<a href="{h}">{esc(t)}</a>' for h, t in p['related_scenes']) + '</p>'
    out = head(p['meta_title'], p['description'], p['url'], 'article', ld, extra) + nav('blog')
    out += f"""<header class="scene-head"><div class="wrap">
<p class="kicker"><a href="/blog">SLOP: The Musical · Blog</a></p>
<h1>{esc(p['headline'])}</h1>
<p class="post-meta"><time datetime="{p['date']}">{p['nice_date']}</time><span>By <strong>Barry Floore</strong></span><span>{p['minutes']} min read</span></p>
{note}
</div></header>
<main>
<article class="post"><div class="wrap">
<div class="prose">
{p['body']}
</div>
{rel}
{engage(p)}
{comments()}
</div></article>
<section class="more"><div class="wrap">
<h2>Keep reading</h2>
<div class="cards">
{chr(10).join(card(o) for o in others)}
</div>
<p class="related"><a href="/blog">All posts</a></p>
</div></section>
</main>
{FOOTER}{ENGAGE_JS}
</body>
</html>
"""
    return out


def blog_index(posts):
    ld = [{"@context": "https://schema.org", "@type": "Blog", "name": "SLOP: The Musical blog",
           "url": SITE + '/blog', "description": "Process posts from the making of SLOP: The Musical, a musical comedy about AI, art and authorship by Barry Floore.",
           "author": AUTHOR, "publisher": PUBLISHER,
           "blogPost": [{"@type": "BlogPosting", "headline": p['headline'], "url": p['url'],
                         "datePublished": p['date'], "description": p['description']} for p in posts]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "SLOP: The Musical", "item": SITE + '/'},
              {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + '/blog'}]}]
    desc = "Process posts from the making of SLOP: The Musical: the Latin opera, the llama, the AI glitches we kept and the ones we cut."
    extra = (f'<meta property="og:title" content="Blog | SLOP: The Musical">\n<meta property="og:description" content="{esc(desc)}">\n'
             f'<meta name="twitter:title" content="Blog | SLOP: The Musical">\n<meta name="twitter:description" content="{esc(desc)}">\n')
    items = '\n'.join(f'<li data-search="{esc((p["headline"] + " " + p["description"] + " " + p["text"]).lower())}">{card(p)}</li>' for p in posts)
    out = head('Blog | SLOP: The Musical', desc, SITE + '/blog', 'website', ld, extra) + nav('blog')
    out += f"""<header class="scene-head"><div class="wrap">
<p class="kicker">SLOP: The Musical</p>
<h1>Blog<span class="accent">.</span></h1>
<p class="lede">Process posts from the making of the show, by Barry Floore.</p>
<a class="clips" href="{SHORTS}" target="_blank" rel="noopener">Watch the clips on YouTube</a>
<form class="search" role="search" onsubmit="return false">
<label class="vh" for="q">Search the blog</label>
<input id="q" type="search" placeholder="Search posts" autocomplete="off">
</form>
</div></header>
<main><div class="wrap">
<ul class="post-list" id="posts">
{items}
</ul>
<p class="empty" id="empty" hidden>No posts match that search yet.</p>
</div></main>
{FOOTER}<script>
(function(){{var q=document.getElementById('q'),li=[].slice.call(document.querySelectorAll('#posts li')),e=document.getElementById('empty');
function run(){{var w=q.value.toLowerCase().trim().split(/\\s+/).filter(Boolean),n=0;
li.forEach(function(x){{var s=x.getAttribute('data-search'),ok=w.every(function(t){{return s.indexOf(t)>-1}});x.hidden=!ok;if(ok)n++}});
e.hidden=n>0;}}
var p=new URLSearchParams(location.search).get('q');if(p){{q.value=p;run();}}
q.addEventListener('input',run);}})();
</script>
</body>
</html>
"""
    return out


def feed(posts):
    items = []
    for p in posts:
        d = datetime.strptime(p['order'], '%Y-%m-%dT%H:%M').strftime('%a, %d %b %Y %H:%M:00 +0000')
        items.append(f"""<item><title>{esc(p['headline'])}</title><link>{p['url']}</link><guid isPermaLink="true">{p['url']}</guid><pubDate>{d}</pubDate><dc:creator>Barry Floore</dc:creator><description>{esc(p['description'])}</description></item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>SLOP: The Musical blog</title>
<link>{SITE}/blog</link>
<atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml"/>
<description>Process posts from the making of SLOP: The Musical, by Barry Floore.</description>
<language>en-us</language>
{chr(10).join(items)}
</channel>
</rss>
"""


def llms(posts):
    lines = ["# SLOP: The Musical", "",
             "> A one-act musical comedy about AI, art and authorship, set in and around one Miami building. Conceived, written and assembled by Barry Floore (b. Floore), with AI language models credited openly as co-writers.", "",
             "## Main pages", "",
             f"- [Home]({SITE}/): the show, music, scene list, characters and contact",
             f"- [FAQ]({SITE}/faq): the story, how it was written with AI, music, staging and casting",
             f"- [Credits]({SITE}/credits): which AI models co-wrote which characters and songs",
             f"- [Blog]({SITE}/blog): process posts",
             f"- [YouTube clips]({SHORTS}): short clips from the show on the @slopthemusical channel", "", "## Blog posts", ""]
    lines += [f"- [{p['headline']}]({p['url']}): {p['description']}" for p in posts]
    lines += ["", "## Scenes", ""]
    for f in sorted(os.listdir(os.path.join(ROOT, 'scenes'))):
        if f.endswith('.html') and f != '11-the-agent.html':
            t = re.search(r'<title>(.*?)</title>', open(os.path.join(ROOT, 'scenes', f), encoding='utf-8').read())
            lines.append(f"- [{html.unescape(t.group(1)) if t else f}]({SITE}/scenes/{f[:-5]})")
    return '\n'.join(lines) + '\n'


def replace_between(path, start, end, new):
    s = open(path, encoding='utf-8').read()
    i, j = s.find(start), s.find(end)
    if i < 0 or j < 0:
        sys.exit(f'markers missing in {path}')
    s = s[:i + len(start)] + new + s[j:]
    open(path, 'w', encoding='utf-8').write(s)


def home_block(posts):
    lis = '\n'.join(f'          <li><a href="{p["path"]}"><span class="hp-d">{p["nice_date"]}</span><span class="hp-t">{esc(p["headline"])}</span><span class="hp-x">{esc(p["description"])}</span></a></li>' for p in posts[:2])
    return f"""
        <p class="sec-label">From the blog</p>
        <h2 class="blog-title">Latest posts<span class="accent">.</span></h2>
        <ul class="home-posts">
{lis}
        </ul>
        <p class="home-posts-all"><a href="/blog">All posts and search</a></p>
        """


def sitemap_block(posts):
    newest = max(p.get('modified', p['date']) for p in posts)
    rows = [f'  <url>\n    <loc>{SITE}/blog</loc>\n    <lastmod>{newest}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n  </url>']
    rows += [f'  <url>\n    <loc>{p["url"]}</loc>\n    <lastmod>{p.get("modified", p["date"])}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>' for p in posts]
    return '\n' + '\n'.join(rows) + '\n  '


def main():
    posts = load()
    os.makedirs(os.path.join(ROOT, 'blog'), exist_ok=True)
    for p in posts:
        open(os.path.join(ROOT, 'blog', p['slug'] + '.html'), 'w', encoding='utf-8').write(post_page(p, posts))
    live = {p['slug'] + '.html' for p in posts} | {'index.html'}
    for f in os.listdir(os.path.join(ROOT, 'blog')):
        if f.endswith('.html') and f not in live:
            os.remove(os.path.join(ROOT, 'blog', f))
    open(os.path.join(ROOT, 'blog', 'index.html'), 'w', encoding='utf-8').write(blog_index(posts))
    open(os.path.join(ROOT, 'blog', 'feed.xml'), 'w', encoding='utf-8').write(feed(posts))
    os.makedirs(os.path.join(ROOT, 'api'), exist_ok=True)
    json.dump([p['slug'] for p in posts], open(os.path.join(ROOT, 'api', '_slugs.json'), 'w'))
    open(os.path.join(ROOT, 'llms.txt'), 'w', encoding='utf-8').write(llms(posts))
    replace_between(os.path.join(ROOT, 'index.html'), '<!-- BLOG:START -->', '<!-- BLOG:END -->', home_block(posts))
    replace_between(os.path.join(ROOT, 'sitemap.xml'), '<!-- BLOG:START -->', '<!-- BLOG:END -->', sitemap_block(posts))
    print('built', len(posts), 'posts:', ', '.join(p['slug'] for p in posts))


if __name__ == '__main__':
    main()
