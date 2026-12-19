#!/usr/bin/env python3
"""
Standalone CLI scraper for Mitula and Mubawab.
Usage:
    python scrapper.py --city <ville> [--site mitula|mubawab|both]
Example:
    python scrapper.py --city casablanca --site both
"""
import argparse
import re
import time
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

class BaseScraper:
    """
    Base scraper for paginated real estate listings.
    """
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
        resp = requests.get(url, headers=self.headers, timeout=10)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, 'html.parser')

    def extract_from_article(self, article):
        # Title
        title_tag = article.select_one('h2.listing-card__title-and-extra-info__title, h1.propTitle')
        titre = title_tag.get_text(strip=True) if title_tag else ''
        # Price
        price_tag = article.select_one('span.price__actual, .orangeTit')
        prix = re.sub(r"[^0-9]", "", price_tag.get_text()) if price_tag else ''
        # Description
        desc_tag = article.select_one('div.listing-card__description, .blockProp > p')
        description = desc_tag.get_text(strip=True) if desc_tag else ''
        # URL
        link_tag = article.find('a', href=True)
        href = link_tag['href'] if link_tag else ''
        url = href if href.startswith('http') else urljoin(self.base_url, href)
        # Images
        images = []
        for img in article.select(self.image_selector):
            src = img.get('data-src') or img.get('src')
            if src:
                img_url = src if src.startswith('http') else urljoin(self.base_url, src)
                images.append(img_url)
        return {'titre': titre, 'prix': prix, 'description': description, 'url': url, 'images': images}

    def scrape_page(self, page=1):
        url = self.get_page_url(page)
        try:
            soup = self.fetch_soup(url)
        except Exception:
            return []
        articles = soup.select(self.article_selector)
        results = []
        for art in articles:
            data = self.extract_from_article(art)
            results.append(data)
            time.sleep(random.uniform(0.5, 1.5))
        return results

    def scrape_all(self, start_page=1):
        all_results = []
        page = start_page
        while True:
            batch = self.scrape_page(page)
            if not batch:
                break
            all_results.extend(batch)
            page += 1
        return all_results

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
            article_selector='',  # not used in MubawabScraper
            image_selector=''     # not used in MubawabScraper
        )

    def scrape_all(self, start_page=1):
        """
        Scrape all detail pages for Mubawab by collecting links then parsing each.
        """
        all_results = []
        page = start_page
        while True:
            page_url = self.get_page_url(page)
            try:
                soup = self.fetch_soup(page_url)
            except Exception:
                break
            # Collect links from h2.listingTit
            link_elements = soup.select('h2.listingTit a[href]')
            if not link_elements:
                break
            detail_urls = []
            for a in link_elements:
                href = a['href']
                url = href if href.startswith('http') else urljoin(self.base_url, href)
                detail_urls.append(url)
            if not detail_urls:
                break
            # Parse each detail page
            for detail_url in detail_urls:
                try:
                    detail_soup = self.fetch_soup(detail_url)
                except Exception:
                    continue
                # Title
                title_tag = detail_soup.find('h1', class_='propTitle') or detail_soup.select_one('.blockProp .searchTitle')
                titre = title_tag.get_text(strip=True) if title_tag else ''
                # Price
                price_tag = detail_soup.select_one('.orangeTit')
                prix = re.sub(r"[^0-9]", "", price_tag.get_text()) if price_tag else ''
                # Description
                desc_tag = detail_soup.select_one('.blockProp > p')
                description = desc_tag.get_text(strip=True) if desc_tag else ''
                # Image
                img_tag = detail_soup.select_one('section.adform .photos img')
                img_url = img_tag.get('data-src') or img_tag.get('src') if img_tag else None
                images = []
                if img_url:
                    img_full = img_url if img_url.startswith('http') else urljoin(self.base_url, img_url)
                    images.append(img_full)
                all_results.append({
                    'titre': titre,
                    'prix': prix,
                    'description': description,
                    'url': detail_url,
                    'images': images
                })
                time.sleep(random.uniform(0.5, 1.5))
            page += 1
            print(images)
        return all_results
