#!/usr/bin/env python3
"""
rental/scrapper.py
Standalone CLI scraper for Mitula and Mubawab with pagination and limit.
Usage:
    python -m rental.scrapper --city <ville> [--site mitula|mubawab|both] [--start-page N] [--max-listings M]
Example:
    python -m rental.scrapper --city casablanca --site both --start-page 1 --max-listings 5
"""
import argparse
import re
import time
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

class BaseScraper:
    def __init__(self, base_url, city, url_template, article_selector, image_selector):
        self.base_url = base_url.rstrip('/')
        self.city = city
        self.url_template = url_template
        self.article_selector = article_selector
        self.image_selector = image_selector
        self.headers = {
            'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                           'AppleWebKit/537.36 (KHTML, like Gecko) '
                           'Chrome/134.0.0.0 Safari/537.36'),
            'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8'
        }

    def get_page_url(self, page):
        return self.base_url + self.url_template.format(city=self.city, page=page)

    def fetch_soup(self, url):
        r = requests.get(url, headers=self.headers, timeout=10)
        r.raise_for_status()
        return BeautifulSoup(r.text, 'html.parser')

    def extract_from_article(self, art):
        # title
        t = art.select_one(self.article_selector + ' .listing-card__title-and-extra-info__title') or \
            art.select_one('.propTitle')
        titre = t.get_text(strip=True) if t else ''
        # price
        p = art.select_one('span.price__actual') or art.select_one('.orangeTit')
        prix = re.sub(r'[^0-9]', '', p.get_text()) if p else ''
        # desc
        d = art.select_one(self.article_selector + ' .listing-card__description') or art.select_one('.blockProp > p')
        description = d.get_text(strip=True) if d else ''
        # link
        a = art.find('a', href=True)
        url = a['href'] if a and a['href'].startswith('http') else urljoin(self.base_url, a['href'] if a else '')
        # images: fetch from detail page for Mitula
        images = []
        try:
            detail_soup = self.fetch_soup(url)
            for img in detail_soup.select('div.swiper-slide img'):
                src = img.get('src')
                if src:
                    images.append(src)
        except Exception as e:
            print('Error fetching images from detail page:', e)
        return {
            'titre': titre,
            'prix': prix,
            'description': description,
            'url': url,
            'images': images
        }

    def scrape_page(self, page=1):
        url = self.get_page_url(page)
        try:
            soup = self.fetch_soup(url)
        except:
            return []
        arts = soup.select(self.article_selector)
        results = []
        for art in arts:
            results.append(self.extract_from_article(art))
            time.sleep(0.1)
        return results

    def scrape_all(self, start_page=1, max_listings=None):
        all_ = []
        page = start_page
        while True:
            batch = self.scrape_page(page)
            if not batch:
                break
            all_.extend(batch)
            if max_listings and len(all_) >= max_listings:
                break
            page += 1
        return all_[:max_listings] if max_listings else all_

class MitulaScraper(BaseScraper):
    def __init__(self, city):
        super().__init__(
            base_url='https://immo.mitula.ma',
            city=city.lower().replace(' ', '-'),
            url_template='/immo/location-{city}?page={page}',
            article_selector='article.listing.listing-card',
            image_selector='img.listing-card__image__resource'
        )

class MubawabScraper(BaseScraper):
    def __init__(self, city):
        super().__init__(
            base_url='https://www.mubawab.ma',
            city=city.lower().replace(' ', '-'),
            url_template='/fr/ct/{city}/immobilier-a-louer-all:sc:apartment-rent,house-rent:p:{page}',
            article_selector='',      # not used
            image_selector=''         # not used
        )

    def scrape_all(self, start_page=1, max_listings=None):
        all_ = []
        page = start_page
        while True:
            url = self.get_page_url(page)
            try:
                soup = self.fetch_soup(url)
            except:
                break
            links = [a['href'] for a in soup.select('h2.listingTit a[href]')]
            if not links:
                break
            for href in links:
                if max_listings and len(all_) >= max_listings:
                    return all_[:max_listings]
                full = href if href.startswith('http') else urljoin(self.base_url, href)
                try:
                    ds = self.fetch_soup(full)
                except:
                    continue
                t = ds.select_one('h1.propTitle') or ds.select_one('.blockProp .searchTitle')
                titre = t.get_text(strip=True) if t else ''
                p = ds.select_one('.orangeTit')
                prix = re.sub(r'[^0-9]', '', p.get_text()) if p else ''
                d = ds.select_one('.blockProp > p')
                desc = d.get_text(strip=True) if d else ''
                # Improved image handling for Mubawab
                images = []
                try:
                    img_elements = ds.select('div.overlayPhoto img')
                    for img in img_elements:
                        src = img.get('src')
                        if src:
                            images.append(src)
                    # Fallback: if no images found, try to get the main image
                    if not images:
                        img = ds.select_one('img')
                        if img:
                            src = img.get('src')
                            if src:
                                images.append(src)
                except Exception as e:
                    print('Error fetching images from Mubawab detail page:', e)
                all_.append({
                    'titre': titre,
                    'prix': prix,
                    'description': desc,
                    'url': full,
                    'images': images
                })
                time.sleep(0.1)
            page += 1
        return all_[:max_listings] if max_listings else all_

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--city', required=True)
    p.add_argument('--site', choices=['mitula','mubawab','both'], default='both')
    p.add_argument('--start-page', type=int, default=1)
    p.add_argument('--max-listings', type=int, default=0)
    args = p.parse_args()

    start = args.start_page
    limit = args.max_listings or None

    scrs = []
    if args.site in ('mitula','both'):
        scrs.append(('Mitula', MitulaScraper(args.city)))
    if args.site in ('mubawab','both'):
        scrs.append(('Mubawab', MubawabScraper(args.city)))

    for name, sc in scrs:
        print(f"\n==== {name.upper()} – {args.city} (page {start}) ====")
        res = sc.scrape_all(start_page=start, max_listings=limit)
        if not res:
            print("Aucune annonce trouvée.")
            continue
        print(f"Total annonces récupérées: {len(res)}\n")
        for x in res:
            print(f"Titre : {x['titre']}\nPrix  : {x['prix']}\nURL   : {x['url']}\nImage : {x['images'][0] if x['images'] else 'N/A'}\nDesc. : {x['description'][:80]}...\n{'-'*40}")
