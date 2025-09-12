import scrapy
from urllib.parse import urljoin

from .base_spider import BaseSpider
from utils.spider_utils import SpiderUtils


class LinkExtractorSpider(BaseSpider):
    name = 'link_extractor'
    
    def __init__(self, url=None, fetch_titles=True, *args, **kwargs):
        super().__init__(url=url, fetch_titles=fetch_titles, *args, **kwargs)
    
    def parse(self, response):
        """Parse page and extract all href links and corresponding text."""
        # Check for anti-crawler response
        if self._check_anti_crawler_response(response):
            return
        
        current_url = response.url
        
        # Extract all a tags
        links = response.css('a[href]')
        
        # Reset stop processing flag
        self.should_stop_processing = False
        
        for link in links:
            # Check if should stop processing
            if self.should_stop_processing:
                self.logger.info("🚫 Detected anti-crawler page, stopping processing of remaining links")
                break
            
            # Extract href attribute
            href = link.css('::attr(href)').get()
            if not href:
                continue
            
            # Extract link text
            text = link.css('::text').get()
            if text:
                text = text.strip()
            else:
                # If no direct text, try to get child element text
                text = ''.join(link.css('*::text').getall()).strip()
            
            # Check text length
            if text and (len(text) < 5 or len(text) > 100):
                if len(text) < 5:
                    self.logger.debug(f"Link text too short ({len(text)} chars), skipping: {text}")
                else:
                    self.logger.debug(f"Link text too long ({len(text)} chars), skipping: {text[:50]}...")
                continue
            
            # Process relative URL
            absolute_url = urljoin(current_url, href)
            
            # Process the link
            yield from self._process_link(absolute_url, text, current_url)
        
        self.logger.info(f'Extracted {len(links)} links from {current_url}')
    
