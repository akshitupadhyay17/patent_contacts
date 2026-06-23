import re
from urllib.parse import urljoin, urlparse

import scrapy
from scrapy_playwright.page import PageMethod
from banner_witcoff_scraper.items import PeopleProfileItem


class PeopleSpider(scrapy.Spider):
    name = "people"
    allowed_domains = ["bannerwitcoff.com"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.profile_urls = set()
        self.visited_pages = set()
        self.profile_count = 0

    def start_requests(self):
        yield scrapy.Request(
            "https://bannerwitcoff.com/people-sitemap.xml",
            callback=self.parse_sitemap,
            errback=self.errback,
        )
        yield scrapy.Request(
            "https://bannerwitcoff.com/people/",
            callback=self.parse_directory,
            errback=self.errback,
            meta={"playwright": False},
        )

    def parse_directory(self, response):
        page_url = response.url
        self.logger.info("Parsing people directory: %s", page_url)
        self.visited_pages.add(page_url)

        profile_links = self.extract_profile_links(response)
        if not profile_links and not response.meta.get("playwright"):
            self.logger.info(
                "No profile links found in static page. Falling back to Playwright for %s",
                page_url,
            )
            yield scrapy.Request(
                page_url,
                callback=self.parse_directory,
                errback=self.errback,
                meta={
                    "playwright": True,
                    "playwright_page_methods": [
                        PageMethod("wait_for_selector", "#wpv-view-layout-9336"),
                        PageMethod("wait_for_timeout", 3000),
                    ],
                },
                dont_filter=True,
            )
            return

        for profile_url in profile_links:
            if profile_url in self.profile_urls:
                continue
            self.profile_urls.add(profile_url)
            yield scrapy.Request(
                profile_url,
                callback=self.parse_profile,
                errback=self.errback,
                meta={"profile_url": profile_url},
            )

        next_page = self.find_next_page(response)
        if next_page and next_page not in self.visited_pages:
            self.logger.info("Found next directory page: %s", next_page)
            yield scrapy.Request(
                next_page,
                callback=self.parse_directory,
                errback=self.errback,
                meta={"playwright": False},
            )

    def parse_sitemap(self, response):
        self.logger.info("Parsing people sitemap: %s", response.url)
        profile_links = [
            text.strip()
            for text in response.xpath('//*[local-name()="loc"]/text()').getall()
            if text.strip()
        ]
        self.logger.info("Found %d sitemap URLs", len(profile_links))
        for profile_url in profile_links:
            normalized = self.normalize_profile_url(response.url, profile_url)
            if not normalized:
                continue
            if normalized in self.profile_urls:
                continue
            self.profile_urls.add(normalized)
            yield scrapy.Request(
                normalized,
                callback=self.parse_profile,
                errback=self.errback,
                meta={"profile_url": normalized},
            )

    def extract_profile_links(self, response):
        profile_links = set()
        for href in response.css("a::attr(href)").getall():
            normalized = self.normalize_profile_url(response.url, href)
            if normalized:
                profile_links.add(normalized)
        self.logger.info("Found %d unique profile links on %s", len(profile_links), response.url)
        return profile_links

    def normalize_profile_url(self, base_url, href):
        if not href:
            return None
        href = href.strip()
        if href.startswith("//"):
            href = "https:" + href
        if href.startswith("/"):
            href = urljoin("https://bannerwitcoff.com", href)
        if not href.startswith("http"):
            return None

        parsed = urlparse(href)
        if not parsed.netloc.endswith("bannerwitcoff.com"):
            return None
        path = parsed.path.rstrip("/")
        if path == "/people" or path == "":
            return None
        if re.search(r"/people/page/\d+$", path):
            return None
        if not path.startswith("/people/"):
            return None

        normalized = parsed._replace(query="", fragment="").geturl()
        return normalized

    def find_next_page(self, response):
        next_page = response.css('link[rel="next"]::attr(href)').get()
        if next_page:
            return response.urljoin(next_page)
        next_page = response.xpath(
            '//a[contains(@class, "next") or contains(normalize-space(string()), "Next")]/@href'
        ).get()
        if next_page:
            return response.urljoin(next_page)
        return None

    def parse_profile(self, response):
        profile_url = response.meta.get("profile_url", response.url)
        name = response.css("h2.bio__name::text").get(default="").strip()
        job_role = response.css("h3.bio__position::text").get(default="").strip()
        office = response.css("h4.bio__office::text").get(default="").strip()
        email = response.css("span.bio__email a::attr(href)").re_first(r"mailto:(.+)") or ""
        email = email.strip()
        phone = response.css("span.bio__telephone::text").get(default="").strip()

        if not name or not job_role:
            self.logger.info("Skipping non-employee page: %s", profile_url)
            return

        services = response.css("#collapse-practices li a::text").getall()
        if not services:
            services = [text.strip() for text in response.css("#collapse-practices li::text").getall() if text.strip()]
        services = [text for text in services if text and not text.lower().startswith("named to")]
        services_text = "; ".join(services)

        self.profile_count += 1
        self.logger.info("Processed profile %d: %s", self.profile_count, profile_url)

        yield PeopleProfileItem(
            name=name,
            job_role=job_role,
            email=email,
            phone_number=phone,
            office=office,
            services_practice_areas=services_text,
            profile_url=profile_url,
        )

    def errback(self, failure):
        request = failure.request
        self.logger.error("Request failed: %s (%s)", request.url, failure.value)
