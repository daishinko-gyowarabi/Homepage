"""ブログ（コラム）のページを作るスクリプト

使い方:  python3 tools/blog/build.py
- tools/blog/posts/*.html（先頭のコメントに slug/title/date/description/category）を読み、
  public/blog/<slug>.html と public/blog/index.html を作り直す
- public/sitemap.xml のブログ部分も更新する
- 公開日（date）が今日より先の記事は出力しない（予約投稿の代わり）
"""
import datetime, html, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PUB = ROOT / 'public'
POSTS = ROOT / 'tools' / 'blog' / 'posts'
SITE = 'https://daishinkogyo-warabi.com'
TODAY = datetime.date.today()

base = (PUB / 'company.html').read_text()
HEAD_END = base.index('<main')
FOOT_START = base.index('</main>') + len('</main>')
head_tpl, foot_tpl = base[:HEAD_END], base[FOOT_START:]


def page(title, desc, url, main, og_type='article', extra_head=''):
    h = head_tpl
    full = f'{title}｜有限会社大伸工業'
    h = re.sub(r'<title>.*?</title>', f'<title>{html.escape(full)}</title>', h)
    h = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + html.escape(desc), h)
    h = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + html.escape(desc), h)
    h = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + html.escape(full), h)
    h = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, h)
    h = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, h)
    h = re.sub(r'(<meta property="og:type" content=")[^"]*', lambda m: m.group(1) + og_type, h)
    h = h.replace('</head>', extra_head + '</head>', 1)
    out = h + main + foot_tpl
    out = out.replace(' aria-current="page"', '')
    out = out.replace('<a href="/blog">', '<a href="/blog" aria-current="page">')
    return out


def read_post(p):
    s = p.read_text()
    m = re.match(r'<!--(.*?)-->', s, re.S)
    meta = dict(line.split(':', 1) for line in m.group(1).strip().splitlines())
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    meta['body'] = s[m.end():].strip()
    meta['d'] = datetime.date.fromisoformat(meta['date'])
    return meta


def jdate(d):
    return f'{d.year}年{d.month}月{d.day}日'


posts = sorted((read_post(p) for p in POSTS.glob('*.html')), key=lambda x: x['d'], reverse=True)
if '--all' not in sys.argv:
    posts = [p for p in posts if p['d'] <= TODAY]
(PUB / 'blog').mkdir(exist_ok=True)
for old in (PUB / 'blog').glob('*.html'):
    old.unlink()

CTA = ('<aside class="blog-cta"><p class="blog-cta-title">お住まいのことで気になることはありませんか？</p>'
       '<p>大伸工業は、蕨市で昭和62年から塗装・防水・リフォーム工事を続けている地元の会社です。お見積りは無料。「まだ工事は早いかな？」というご相談も歓迎です。</p>'
       '<div class="blog-cta-actions"><a class="button red" href="/contact">お問い合わせフォーム<span class="arrow" aria-hidden="true">→</span></a>'
       '<a class="button" href="tel:0484312045">電話 048-431-2045<span class="arrow" aria-hidden="true">→</span></a></div></aside>')

for i, p in enumerate(posts):
    url = f'{SITE}/blog/{p["slug"]}'
    others = [q for q in posts if q is not p][:3]
    rel = ''.join(f'<li><a href="/blog/{q["slug"]}">{html.escape(q["title"])}</a></li>' for q in others)
    rel_html = f'<nav class="blog-related" aria-label="ほかの記事"><h2>ほかの記事</h2><ul>{rel}</ul></nav>' if rel else ''
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p['title'], "description": p['description'],
          "datePublished": p['date'], "dateModified": p['date'], "mainEntityOfPage": url,
          "author": {"@type": "Organization", "name": "有限会社大伸工業", "url": SITE + '/'},
          "publisher": {"@type": "Organization", "name": "有限会社大伸工業", "logo": {"@type": "ImageObject", "url": SITE + '/assets/img/logo.png'}},
          "image": SITE + '/assets/img/ogp.jpg'}
    extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
    main = (f'<main id="main" tabindex="-1" class="main submain blog-page">'
            f'<nav class="breadcrumb" aria-label="現在位置"><a href="/">HOME</a><span aria-hidden="true">/</span><a href="/blog">コラム</a><span aria-hidden="true">/</span><span aria-current="page">{html.escape(p["title"])}</span></nav>'
            f'<section class="blog-head"><p class="v2-kicker">COLUMN｜{html.escape(p["category"])}</p><h1>{html.escape(p["title"])}</h1>'
            f'<p class="blog-meta"><time datetime="{p["date"]}">{jdate(p["d"])}</time>　文：有限会社大伸工業</p></section>'
            f'<article class="blog-body">{p["body"]}{CTA}</article>{rel_html}</main>')
    (PUB / 'blog' / f'{p["slug"]}.html').write_text(page(p['title'], p['description'], url, main, extra_head=extra))

cards = ''.join(
    f'<li><a href="/blog/{p["slug"]}"><p class="blog-card-meta"><time datetime="{p["date"]}">{jdate(p["d"])}</time>｜{html.escape(p["category"])}</p>'
    f'<h2>{html.escape(p["title"])}</h2><p>{html.escape(p["description"])}</p><span>続きを読む →</span></a></li>' for p in posts)
idx_main = ('<main id="main" tabindex="-1" class="main submain blog-page">'
            '<nav class="breadcrumb" aria-label="現在位置"><a href="/">HOME</a><span aria-hidden="true">/</span><span aria-current="page">コラム</span></nav>'
            '<section class="blog-head"><p class="v2-kicker">COLUMN</p><h1>コラム（お役立ち情報）</h1>'
            '<p class="blog-meta">外壁塗装・屋根塗装・防水工事のこと、お住まいのお手入れのことを、蕨市の塗装店がわかりやすくお伝えします。</p></section>'
            f'<ul class="blog-list">{cards or "<li class=blog-empty>記事は準備中です。</li>"}</ul></main>')
(PUB / 'blog' / 'index.html').write_text(page('コラム（お役立ち情報）',
    '埼玉県蕨市の塗装店・大伸工業のコラム。外壁塗装・屋根塗装・防水工事の時期や費用、業者選びなど、お住まいのお手入れに役立つ情報をお届けします。',
    f'{SITE}/blog', idx_main, og_type='website'))

# サイトマップ
sm = (PUB / 'sitemap.xml').read_text()
sm = re.sub(r'\s*<url><loc>https://daishinkogyo-warabi\.com/blog[^<]*</loc>.*?</url>', '', sm)
add = f'\n  <url><loc>{SITE}/blog</loc><lastmod>{(posts[0]["date"] if posts else TODAY.isoformat())}</lastmod></url>'
add += ''.join(f'\n  <url><loc>{SITE}/blog/{p["slug"]}</loc><lastmod>{p["date"]}</lastmod></url>' for p in posts)
sm = sm.replace('\n</urlset>', add + '\n</urlset>')
(PUB / 'sitemap.xml').write_text(sm)
print('posts:', [p['slug'] for p in posts])
