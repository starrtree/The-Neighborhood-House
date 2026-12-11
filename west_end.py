"""Build the West End redesign over the preserved HTML. Original records supply the copy and links."""
from html import escape
from pathlib import Path
import re

from lxml import html

PANELS = [
    ('Basic Needs', 'basic-needs', 'd07802abc14f46'),
    ('Advocacy', 'advocacy', 'efd9e96fa569ff'),
    ('Athletics, Recreation and Arts & Culture', 'athletics-recreation-and-arts-culture', 'd8708983b5611f'),
    ('Health and Nutrition', 'health-and-nutrition', '7238ce6875587c'),
    ('Education and Training', 'education-and-training', '9fd50f4eff2607'),
    ('Community Development/Leadership', 'community-development-leadership', 'a5dbc4245fcaba'),
]


def fragment(markup):
    return html.fragment_fromstring(markup)


def text(element):
    return ' '.join(element.text_content().split())


def element(tag, value='', **attributes):
    node = html.Element(tag, attributes)
    node.text = value
    return node


def slug(value):
    return re.sub('[^a-z0-9]+', '-', value.lower()).strip('-')


def reset_main(main, *sections):
    footer = main.get_element_by_id('socket')
    for child in list(main):
        main.remove(child)
    main.extend([*sections, footer])


def heading(kicker, title, deck=''):
    head = fragment('<header class="we-heading"><div class="we-width"></div></header>')
    head[0].extend([element('p', kicker, **{'class': 'we-kicker'}), element('h1', title)])
    if deck:
        head[0].append(element('p', deck, **{'class': 'we-deck'}))
    return head


def strip(ident):
    deck = fragment(f'<section class="classic-accordion we-strip" id="{ident}" aria-label="Program areas"><div class="classic-track"></div><div class="classic-slide-controls"><button aria-label="Previous program" type="button" data-slide="-1">‹</button><button aria-label="Next program" type="button" data-slide="1">›</button></div></section>')
    for label, path, photo in PANELS:
        card = element('a', href=f'/programs-services/{path}/', **{'class': 'classic-panel'})
        card.append(html.Element('img', src=f'/media/{photo}.webp', alt='', loading='lazy'))
        card.append(element('span', label.replace('/', ' / ')))
        deck[0].append(card)
    return deck


def homepage(main):
    news = main.get_element_by_id('newsbox-2')
    signup = main.xpath('.//a[contains(@href,"list-manage.com/subscribe")]')[0].get('href')
    # The preservation build supplies the original artwork, links and panel order.
    hero = main.find_class('classic-hero')[0]
    hero.insert(0, element('h1', 'The Neighborhood House', **{'class': 'nh-sr'}))
    for link in hero.find_class('classic-hero-actions')[0]:
        label = link[0].get('alt')
        link.set('aria-label', label)
        link.append(element('span', label, **{'class': 'we-mobile-destination'}))
    rfp = news.find_class('news-title')[0]
    notice = fragment(f'''<aside class="we-notice"><div class="we-width">
        <strong>News &amp; notices</strong><time datetime="2026-04-21">Apr 21, 2026</time>
        <a href="{escape(rfp.get('href'))}"><img src="/media/rfp-letterhead.webp" width="32" height="32" alt="">Financial Management Consulting Services RFP</a>
        </div></aside>''')
    programs = fragment('''<section class="we-programs we-width"><div class="we-title-row">
       <h2>Programs &amp; services</h2><a class="we-text-link" href="/programs-services/">Explore all programs</a></div></section>''')
    programs.append(strip('home-program-areas'))
    about = fragment('''<section id="av_section_2" class="we-page-directory" aria-labelledby="directory-title">
        <header><p>Find out more about us</p><h2 id="directory-title"><a href="/about/">About The Neighborhood House</a></h2></header>
        </section>''')
    directory = main.find_class('classic-accordion')[0]
    directory.set('aria-labelledby', 'directory-title')
    directory.attrib.pop('aria-label', None)
    about.append(directory)
    bottom = fragment('<section class="we-bulletin we-width"><div><h2>Latest news</h2></div><aside><h2>West End Speaks</h2></aside></section>')
    for item in news.find_class('news-link')[1:]:
        link = item.find_class('news-title')[0]
        row = element('a', href=link.get('href'), **{'class': 'we-news-row'})
        image = item.xpath('.//img')[0]
        if image.get('src') == '/media/011b853de150ff.webp':
            image.set('src','/media/b01d84ea255961.webp')
        row.append(image)
        label = element('span')
        label.extend([element('small', text(item.find_class('news-time')[0]).split(' - ')[0]),element('strong',text(link))])
        row.append(label)
        bottom[0].append(row)
    bottom[0].append(element('a','All news',href='/news/',**{'class':'we-text-link'}))
    bottom[1].extend([element('a','Sign up for the West End Speaks newsletter',href=signup,**{'class':'we-text-link'}),element('a','View the events calendar',href='https://7hillsnh.com/calendar/'),element('a','Contact the House',href='/contact/')])
    reset_main(main, hero, notice, programs, bottom, about)


def programs_page(main):
    intro, details = main.find_class('nh-prose')[:2]
    related = fragment('<nav class="we-related" aria-label="Program resources"></nav>')
    for link in main.xpath('.//a[strong or text()]'):
        if link.get('href') and text(link) in ('Victims of Crime Advocates (VOCA)', 'Trauma Recovery Center', 'WE Speaks Plan'):
            related.append(link)
    body = fragment('<div class="we-width we-program-body"></div>')
    body.append(strip('accordion_slider_1'))
    article = fragment('<article class="we-reading"></article>')
    for block in (intro, details):
        for node in list(block):
            if node.tag == 'p' and text(node).endswith(':'):
                if '6 principal areas' in text(node):
                    # The six program links directly precede this description.
                    continue
                node.tag = 'h2'
            article.append(node)
    article.append(related)
    body.append(article)
    reset_main(main, heading('The Neighborhood House','Programs & services'), body)


def advocacy(main):
    source = main.find_class('nh-prose')[0]
    layout = fragment('''<div class="we-advocacy we-width"><figure><img src="/media/efd9e96fa569ff.webp" width="960" height="540" alt="Community members gathered outside a brick building."></figure><div></div></div>''')
    gallery = layout[0]
    gallery.set('class', 'we-advocacy-photos')
    track = fragment('<div class="we-photo-track" tabindex="0" aria-label="Advocacy photographs"></div>')
    track.append(gallery[0])
    for photo, alt in [
        ('d572311b94cc94','Neighbors with instruments beside a parked van.'),
        ('83735af2272711','Three people smiling together outside.'),
    ]:
        track.append(html.Element('img', src=f'/media/{photo}.webp', alt=alt, loading='lazy'))
    gallery.append(track)
    gallery.append(fragment('<div class="we-photo-controls" hidden><button type="button" data-step="-1" aria-label="Previous photograph">‹</button><span aria-hidden="true">1 / 3</span><button type="button" data-step="1" aria-label="Next photograph">›</button></div>'))
    for item in source.xpath('./ul/li'):
        title = item.xpath('.//strong')[0]
        name = text(title)
        section = element('section', id=slug(name))
        section.append(element('h2', name))
        paragraph = element('p')
        lead = item[0]
        paragraph.text = (lead.tail or '').lstrip(' –-')
        for child in list(item)[1:]:
            paragraph.append(child)
        section.append(paragraph)
        link = lead if lead.tag == 'a' else None
        if link is not None:
            section.append(element('a',name,href=link.get('href'),**{'class':'we-text-link'}))
        layout[1].append(section)
    subnav = main.get_element_by_id('menu-programs')
    related = fragment('<nav class="we-width we-related" aria-label="Programs and services"><a href="/programs-services/">Programs &amp; services</a></nav>')
    for link in subnav.xpath('.//a'):
        if link.get('href') != '/programs-services/advocacy/':
            related.append(link)
    reset_main(main,heading('Programs & services','Advocacy'),layout,related)


def team(main, board):
    cards = list(main.find_class('avia-team-member'))
    grid = fragment('<div class="we-team-grid"></div>')
    for member in cards:
        image = member.find('div/img')
        if image is not None and not board:
            from PIL import Image
            small = image.get('src')
            large = small.replace('.webp', '-portrait.webp')
            if Path('dist' + large).is_file():
                with Image.open('dist' + large) as portrait:
                    image.set('srcset', f"{small} {image.get('width')}w, {large} {portrait.width}w")
                image.set('sizes', '(max-width: 767px) 43vw, (max-width: 1000px) 29vw, (max-width: 1420px) 21vw, 300px')
                image.set('loading', 'lazy')
                image.attrib.pop('fetchpriority', None)
        # Only carry forward a mail action when the displayed address agrees.
        email = member.find('./div[@itemprop="description"]/p')
        if email is not None and '@' in text(email):
            dest = 'mailto:' + text(email).strip()
            if dest in member.xpath('.//a/@href'):
                value = text(email)
                email.clear()
                email.append(element('a', value, href=dest))
        # Archived social overlays include missing or mismatched mailto targets.
        for overlay in member.find_class('team-social'):
            overlay.drop_tree()
        member.find_class('team-member-name')[0].tag = 'h2'
        grid.append(member)
    directory = fragment('<div class="we-width we-team"></div>')
    if board:
        blocks = [e for e in main.find_class('avia_textblock') if text(e)]
        directory.append(blocks[0])
    directory.append(grid)
    if board:
        for block in blocks[1:]:
            directory.append(block)
        other = main.get_element_by_id('av-sc-portfolio-1')
        directory.append(other)
        # Keep the original article destinations without the promotional slider.
        links = fragment('<nav class="we-related" aria-label="News"></nav>')
        for link in main.xpath('//*[@id="avia_feature_image_slider_1"]//h2/a'):
            links.append(link)
        directory.append(links)
    counterpart = ('Staff','/staff/') if board else ('Board and partners','/board-and-partners/')
    directory.append(element('a',counterpart[0],href=counterpart[1],**{'class':'we-text-link'}))
    reset_main(main,heading('The Neighborhood House', 'Board and partners' if board else 'Our staff'),directory)


def history(main):
    intro = main.get_element_by_id('av_section_2').find_class('iconbox_content')[0]
    layout = fragment('<article class="we-history we-width"></article>')
    for title in intro.xpath('.//h3'):
        title.tag = 'h2'
    layout.append(intro)
    entries = list(main.find_class('cd-timeline-content'))
    for entry in entries:
        section = fragment('<section class="we-milestone"></section>')
        section.append(entry.find_class('timeline-date')[0])
        section.append(entry.find_class('cd-timeline-item-title')[0])
        excerpt = entry.find_class('the-excerpt')[0]
        for image in entry.xpath('.//img[not(ancestor::*[contains(@class,"the-excerpt")])]'):
            section.append(image)
        section.append(excerpt)
        layout.append(section)
    reset_main(main,heading('About the House','Our history'),layout)


def reading_page(main, route):
    section_links = []
    if route == '/trauma-recovery-center/':
        for label in main.find_class('nh-prose')[0].xpath('./p[following-sibling::*[1][self::ul]]'):
            label.tag = 'h2'
            label.set('id',slug(text(label)))
            section_links.append((label.get('id'),text(label).strip(':')))
    elif route == '/programs-services/community-development-leadership/':
        for block in main.find_class('nh-resource'):
            name = block.xpath('./ul/li/strong')[0]
            title = text(name).strip(' –-')
            ident = slug(title)
            head = element('h2',title,id=ident)
            block.insert(0,head)
            name.drop_tree()
            section_links.append((ident,title))
        section_links.append(('nh-business-resources','Business Resources'))
    if route == '/programs-services/community-development-leadership/':
        header = main.find_class('nh-story-head')[0]
        header.classes.add('we-planning-head')
        header.append(html.Element('img',src='/media/a5dbc4245fcaba.webp',alt='Neighbors seated around a planning table.',width='1210',height='423'))
    if section_links:
        nav = fragment('<nav class="we-contents we-width" aria-label="On this page"></nav>')
        for ident, label in section_links:
            nav.append(element('a',label,href='#'+ident))
        main.find_class('nh-story-head')[0].addnext(nav)


def redesign(doc, main, route):
    pages = {'/':homepage,'/programs-services/':programs_page,'/programs-services/advocacy/':advocacy,
             '/about/history/':history,'/staff/':lambda m:team(m,False),'/board-and-partners/':lambda m:team(m,True)}
    if not (route in pages or route in ('/donate/','/contact/') or main.find_class('nh-story-head')):
        return
    if 'we-redesign' in doc.find('body').classes:
        return
    doc.find('body').classes.add('we-redesign')
    doc.classes.discard('html_boxed')
    doc.find('head').append(html.Element('link',rel='stylesheet',href='/classic/west-end.css'))
    if route == '/':
        doc.find('body').classes.add('we-home')
    if route in pages:
        pages[route](main)
    else:
        reading_page(main,route)
    if route == '/about/':
        report = main.find_class('nh-report')[0]
        for href,label in [('/about/history/','Our history'),('/staff/','Meet the staff'),('/board-and-partners/','Board and partners')]:
            report.append(element('a',label,href=href))
    if route == '/contact/':
        for title in main.xpath('.//h5'):
            title.tag = 'h2'
    if route == '/donate/':
        main.replace(main.get_element_by_id('av_section_1'),heading('Support the House','Donate'))


if __name__ == '__main__':
    for path in Path('dist').rglob('index.html'):
        source = path.read_text()
        doc = html.fromstring(source)
        main = doc.get_element_by_id('main',None)
        if main is None:
            continue
        route = '/' + str(path.parent.relative_to('dist')).strip('./')
        redesign(doc,main,route.rstrip('/')+'/')
        if 'we-redesign' in doc.find('body').classes:
            path.write_text(html.tostring(doc,encoding='unicode',doctype='<!doctype html>'))
