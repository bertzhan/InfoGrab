"""
Base spider class with common functionality.
"""

import scrapy
from typing import Optional, Set, List, Dict, Any
from urllib.parse import urlparse

from config.redis_config import RedisConfig
from utils.url_utils import URLUtils
from utils.text_utils import TextUtils
from utils.spider_utils import SpiderUtils


class BaseSpider(scrapy.Spider):
    """Base spider class with common functionality."""
    
    # Allow handling anti-crawler status codes
    handle_httpstatus_list = [401, 403, 429, 503]
    
    def __init__(self, url: Optional[str] = None, fetch_titles: bool = True, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Set start URLs
        if url:
            self.start_urls = [URLUtils.normalize_url(url)]
        else:
            self.start_urls = ['https://example.com']
        
        # Configuration
        self.fetch_titles = self._parse_boolean(fetch_titles)
        
        # Load site configuration
        self.site_config = URLUtils.load_site_config()
        
        # Anti-crawler detection state
        self.blocked_domains: Set[str] = set()
        self.anti_crawler_codes = {401, 403, 429, 503}
        self.should_stop_processing = False
        
        # Initialize Redis cache
        self.redis_config = RedisConfig()
        if not self.redis_config.test_connection():
            self.logger.warning("⚠️ Redis connection failed, skipping cache checks")
            self.redis_config = None
    
    def _parse_boolean(self, value: Any) -> bool:
        """Parse boolean value from string or other types."""
        if isinstance(value, str):
            return value.lower() == 'true'
        return bool(value)
    
    def _is_domain_blocked(self, url: str) -> bool:
        """Check if domain is blocked by anti-crawler mechanism."""
        try:
            domain = URLUtils.extract_domain(url)
            return domain in self.blocked_domains if domain else False
        except Exception:
            return False
    
    def _block_domain(self, url: str) -> None:
        """Mark domain as blocked."""
        try:
            domain = URLUtils.extract_domain(url)
            if domain:
                self.blocked_domains.add(domain)
                self.logger.warning(f"🚫 Domain {domain} marked as anti-crawler blocked, skipping all subsequent URLs from this domain")
        except Exception as e:
            self.logger.warning(f"Failed to mark domain: {e}")
    
    def _should_include_url(self, url: str) -> bool:
        """Check if URL should be included based on domain and pattern filtering."""
        current_domain = self._get_current_site_domain()
        return URLUtils.should_include_url(url, current_domain)
    
    def _get_current_site_domain(self) -> Optional[str]:
        """Get current site domain."""
        try:
            if self.start_urls:
                return URLUtils.extract_domain(self.start_urls[0])
            return None
        except Exception as e:
            self.logger.warning(f"Failed to get current site domain: {e}")
            return None
    
    def _check_anti_crawler_response(self, response) -> bool:
        """Check if response indicates anti-crawler measures."""
        if response.status in self.anti_crawler_codes:
            self.logger.warning(f"🚫 Detected anti-crawler response {response.status}, stopping processing for domain: {response.url}")
            self._block_domain(response.url)
            return True
        return False
    
    def _is_url_cached(self, url: str) -> bool:
        """Check if URL is cached."""
        if self.redis_config:
            return self.redis_config.is_url_cached(url)
        return False
    
    def _cache_url(self, url: str, data: Optional[Dict[str, Any]] = None) -> None:
        """Cache URL."""
        if self.redis_config:
            self.redis_config.cache_url(url, data)
    
    def _extract_title_from_response(self, response) -> Optional[str]:
        """Extract title from response."""
        try:
            # Check if it's an anti-bot page
            if SpiderUtils.is_anti_bot_page(response.text):
                self.logger.warning(f"Detected anti-bot page, skipping URL: {response.url}")
                return None
            
            # Try to get title from head
            title = response.css('head title::text').get()
            
            if title:
                title = TextUtils.clean_text(title)
                if TextUtils.is_valid_title(title):
                    return title
                else:
                    # If title is invalid, try h1
                    h1_text = response.css('h1::text').get()
                    if h1_text:
                        h1_text = TextUtils.clean_text(h1_text)
                        if TextUtils.is_valid_title(h1_text):
                            return h1_text
            else:
                # If no title, try h1
                h1_text = response.css('h1::text').get()
                if h1_text:
                    h1_text = TextUtils.clean_text(h1_text)
                    if TextUtils.is_valid_title(h1_text):
                        return h1_text
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Error extracting title: {e}")
            return None
    
    def _create_link_item(self, url: str, text: str, source_url: str):
        """Create a LinkItem."""
        from infograb.items import LinkItem
        
        item = LinkItem()
        item['url'] = url
        item['text'] = text
        item['source_url'] = source_url
        return item
    
    def _process_link(self, url: str, text: str, source_url: str):
        """Process a single link and yield appropriate items."""
        # Check if domain is blocked
        if self._is_domain_blocked(url):
            self.logger.debug(f"Domain blocked, skipping URL: {url}")
            return
        
        # Apply URL filtering
        if not self._should_include_url(url):
            return
        
        # Check Redis cache
        if self._is_url_cached(url):
            self.logger.debug(f"🔄 URL cached, skipping: {url}")
            return
        
        # Create item
        item = self._create_link_item(url, text, source_url)
        
        # If text is empty and title fetching is enabled, request title
        if not item['text'] and self.fetch_titles:
            yield scrapy.Request(
                url=item['url'],
                callback=self.parse_title,
                meta={'item': item},
                dont_filter=True
            )
        else:
            yield item
    
    def parse_title(self, response):
        """Parse page title for empty link text."""
        # Check for anti-crawler response
        if self._check_anti_crawler_response(response):
            self.should_stop_processing = True
            return
        
        item = response.meta['item']
        
        # Extract title
        title = self._extract_title_from_response(response)
        
        if title:
            item['text'] = title
            self.logger.debug(f"Got title: {title[:50]}...")
            yield item
        else:
            self.logger.debug(f"Could not get valid title, skipping: {response.url}")
    
    def closed(self, reason):
        """Called when spider is closed."""
        self.logger.info(f"Spider closed: {reason}")

