"""Run python build.py to regenerate the static site from home.html.in and stays.json."""
import json
import re
from html import escape
from pathlib import Path

root = Path(__file__).parent
rooms = json.loads((root / 'stays.json').read_text())
home = (root / 'home.html.in').read_text()
booking = re.search('class="book"[^>]*href="([^"]+)"', home)[1]

# Sharing URLs target the intended production paths. Preview pages stay noindex.
site = 'https://420treehouses.com/'


def sharing(page, path, image, alt):
    title = re.search(r'<title>(.*?)</title>', page)[1]
    description = re.search(r'name="description" content="([^"]*)"', page)[1]
    tags = {'type': 'website', 'site_name': '420 Treehouses', 'title': title,
            'description': description, 'url': site + path,
            'image': f'{site}assets/{image}.webp', 'image:alt': alt}
    markup = [f'<meta property="og:{key}" content="{value}">' for key, value in tags.items()]
    markup.append('<meta name="twitter:card" content="summary_large_image">')
    return page.replace('{{sharing}}', '\n  '.join(markup))


# Only local file stems belong in routes and media attributes.
for room in rooms:
    for stem in [room['slug'], *room['photos'], *(room['tour'] or {}).values()]:
        if not re.fullmatch('[a-z0-9-]+', stem):
            raise ValueError(f'Invalid file stem: {stem!r}')
    for field in ('name', 'intro', 'heading', 'story'):
        room[field] = escape(room[field])
    room['facts'] = [escape(value) for value in room['facts']]
    room['photos'] = {key: escape(value) for key, value in room['photos'].items()}


def walkthrough(room, tile=False):
    tour = room['tour']
    if not tour:
        return ''
    base = '../assets/' if tile else 'assets/'
    poster = ''
    if tile:
        poster = f"""<picture>
          <source media="(max-width:880px)" srcset="{base}{tour['mobile']}-poster.jpg">
          <img loading="lazy" src="{base}{tour['fullscreen']}-poster.jpg" alt="">
        </picture>"""
    photos = '#photos' if tile else room['slug'] + '/index.html#photos'
    return f"""<button type="button" class="watch" hidden aria-haspopup="dialog"
        data-room="{room['name']}" data-photos="{photos}"
        data-mobile="{base}{tour['mobile']}" data-fullscreen="{base}{tour['fullscreen']}"
        aria-label="Watch Walkthrough of {room['name']}">{poster}<span>Watch Walkthrough</span></button>"""


for room in rooms:
    home = home.replace('{{tour:' + room['slug'] + '}}', walkthrough(room))

labels = ['Maximum guests', 'Sleeping arrangements', 'Bathroom', 'Kitchen', 'Access', 'Season']
links = [f'<a href="{r["slug"]}/index.html" aria-label="View Treehouse at {r["name"]}">View Treehouse ↗</a>' for r in rooms]
columns = ''.join(f'<th scope="col">{r["name"]}</th>' for r in rooms)
rows = ''
for i, label in enumerate(labels):
    cells = ''.join(f'<td>{r["facts"][i]}</td>' for r in rooms)
    rows += f'<tr><th scope="row">{label}</th>{cells}</tr>\n'
actions = ''.join(f'<td>{a}</td>' for a in links)


def facts(room):
    return '<dl>' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k,v in zip(labels,room['facts'],strict=True)) + '</dl>'


stack = ''.join(f'<article><h3>{r["name"]}</h3>{facts(r)}{link}</article>' for r,link in zip(rooms,links))
comparison = f'''<section class="wrap comparison" id="compare">
  <h2>Compare the stays</h2>
  <table aria-label="Compare the treehouses">
    <thead><tr><th scope="col">Stay details</th>{columns}</tr></thead>
    <tbody>{rows}<tr><th scope="row">Explore</th>{actions}</tr></tbody>
  </table>
  <div class="stack">{stack}</div>
</section>'''
homepage = sharing(home, '', 'canopy', 'A green-roofed treehouse above the garden in Cave Junction')
(root/'index.html').write_text(homepage.replace('{{comparison}}', comparison))

header = home.split('<main')[0].replace('href="style.css"', 'href="../style.css"').replace('src="menu.js"', 'src="../menu.js"')
header = header.replace('src="assets/', 'src="../assets/')
header = header.replace('href="assets/', 'href="../assets/')
for anchor in ('top','stays','about','gallery','faq'):
    header = header.replace(f'href="#{anchor}"',f'href="../index.html#{anchor}"')
footer = '<footer' + home.split('<footer')[1]
footer = footer.replace('src="assets/', 'src="../assets/')
footer = re.sub('<small>.*?</small>', '', footer)
for r in rooms:
    name = r['name']
    head = re.sub('<title>.*?</title>', f'<title>{name} | 420 Treehouses</title>', header)
    head = re.sub('name="description" content="[^"]+"', f'name="description" content="{r["intro"]}"', head)
    photos = list(r['photos'].items())
    cover, alt = photos[0]
    head = sharing(head, r['slug'] + '/', cover, alt)
    gallery = ''.join(f'''<a href="../assets/{key}.webp"><img loading="lazy" src="../assets/{key}.webp" alt="{desc}"></a>\n''' for key,desc in photos[1:])
    rule = ' Drones are prohibited at Tokin Tree.' if cover=='tokin' else ''
    page = f'''{head}<main id="main">
  <section class="room-hero">
    <div>
      <a href="../index.html#stays">← Back to All Treehouses</a>
      <h1>{name}</h1>
      <p>{r["intro"]}</p>
      <a class="book" href="{booking}">Book Now ↗</a>
      <small>Opens Newbook reservations</small>
    </div>
    <img src="../assets/{cover}.webp" fetchpriority="high" alt="{alt}">
  </section>
  <section class="wrap profile">
    <div>
      <h2>{r["heading"]}</h2>
      <p>{r["story"]}</p>
      <p>Guests must be 21 or older and sign a liability release at check-in.{rule}</p>
      <a href="../index.html#compare">Compare all three stays →</a>
    </div>
    <div><h3>Stay details</h3>{facts(r)}</div>
  </section>
  <section class="wrap photos" id="photos">
    <h2>Inside and out</h2>
    <div class="tiles">{walkthrough(r, tile=True)}{gallery}</div>
    <dialog aria-label="{name} gallery">
      <button type="button" class="close">Close ×</button>
      <img alt="">
      <div><button type="button" class="prev">← Previous</button>
      <span aria-live="polite"></span><button type="button" class="next">Next →</button></div>
    </dialog>
  </section>
</main>
{footer}'''
    folder = root/r['slug']
    folder.mkdir(exist_ok=True)
    (folder/'index.html').write_text(page)
