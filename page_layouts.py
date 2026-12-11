"""Compose the review site's main visitor pages from their mirrored content."""
from lxml import html
import re


def section(class_name):
    return html.Element('section', {'class': class_name})


def home(main):
    slider = main.get_element_by_id('avia_feature_image_slider_1')
    target = slider.xpath('.//h2/a')[0].get('href')
    notice = html.fragment_fromstring('''<section class="nh-board">
      <a class="nh-paper"><span class="nh-document-type">2026 SHNH RFP</span>
      <h2>Request for Proposals</h2><p>Financial Management Consulting Services</p>
      <span class="nh-document-link">Read the proposal</span></a>
    </section>''')
    notice[0].set('href', target)
    slider.getparent().replace(slider, notice)
    news = main.get_element_by_id('newsbox-2')
    news.classes.add('nh-news')
    pictures = ['/media/rfp-letterhead.webp', '/media/we-renewed-street.webp']
    for link, src in zip(news.find_class('no-news-thumb'), pictures):
        link.classes.discard('no-news-thumb')
        link.append(html.Element('img', src=src, alt='', loading='lazy', width='64', height='64'))
    for item in news.find_class('news-link'):
        # One link per story gives keyboard and screen-reader users one stop.
        picture = item.find_class('news-thumb')[0]
        picture.tag = 'span'
        picture.attrib.pop('href', None)
        headline = item.find_class('news-title')[0]
        headline.addprevious(picture)
    for excerpt in news.find_class('news-excerpt'):
        excerpt.drop_tree()


def about(main):
    header = main.find_class('nh-story-head')[0]
    header.classes.add('nh-about-head')
    nav = main.find_class('nh-story-jumps')[0]
    nav.classes.add('nh-index')
    content = main.find_class('nh-prose')[0]
    story = section('nh-chapters')
    photos = {
        'nh-overview': 'ad9386ce148c84.webp',
        'nh-mission': '16d92218ce3344.webp',
        'nh-vision': '8eb532fab34fe2.webp',
        'nh-values': '549295f4557af2.webp',
    }
    chapter = None
    for child in list(content):
        if child.tag == 'h2':
            ident = child.get('id')
            chapter = section('nh-chapter')
            chapter.set('aria-labelledby', ident)
            banner = html.Element('header', {'class': 'nh-chapter-head'})
            banner.append(html.Element('img', src='/media/' + photos[ident], alt='', loading='lazy'))
            banner.append(child)
            chapter.append(banner)
            story.append(chapter)
            prose = html.Element('div', {'class': 'nh-prose nh-chapter-copy'})
            chapter.append(prose)
        elif chapter is not None:
            prose.append(child)
    report = main.xpath('.//a[normalize-space(.)="2019 Annual Report"]')[0]
    foot = html.Element('p', {'class': 'nh-report'})
    foot.append(report)
    story.append(foot)
    for ident in ('av_section_1', 'av_section_2', 'after_section_2'):
        main.get_element_by_id(ident).drop_tree()
    nav.addnext(story)


def contact(main):
    grid = main.get_element_by_id('av-layout-grid-1')
    panel = section('nh-contact')
    address = grid.find_class('avia_textblock')[0]
    directions = grid.xpath('.//a[contains(@href,"google.com/maps")]')[0]
    directions.attrib.pop('class', None)
    directions.text = 'Get directions'
    location = html.fragment_fromstring('<div class="nh-location"><h1>Get in touch</h1></div>')
    location.extend([address, directions, grid.find_class('classic-handoff')[0]])
    panel.append(location)
    directory = html.fragment_fromstring('<div class="nh-directory"><h2>Main contact</h2><dl></dl></div>')
    for entry in grid.find_class('av_iconlist_title'):
        value = entry.text_content().strip()
        title, _, number = value.partition(':')
        row = html.Element('div')
        label = html.Element('dt')
        label.text = title
        detail = html.Element('dd')
        if entry.find('a') is not None:
            detail.append(entry.find('a'))
            label.text = 'Social media'
        elif title.lower() == 'fax':
            detail.text = number.strip()
        else:
            phone = html.Element('a', href='tel:+1' + re.sub(r'\D', '', number))
            phone.text = number.strip()
            detail.append(phone)
        row.extend([label, detail])
        directory.find('dl').append(row)
    panel.append(directory)
    main.replace(grid, panel)


def donate(main):
    old = main.get_element_by_id('after_section_1')
    text = old.find_class('avia_textblock')[0]
    article = section('nh-giving')
    article.extend([old.find_class('classic-handoff')[0], text])
    main.replace(old, article)


LAYOUTS = {'/': home, '/about/': about, '/contact/': contact, '/donate/': donate}


def apply_layout(document, main, path):
    if path in LAYOUTS:
        LAYOUTS[path](main)
        document.find('head').append(html.Element('link', rel='stylesheet', href='/classic/neighborhood.css'))
