"""
Spider utility functions.
"""

from typing import List, Dict, Any, Optional, Set
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import re

from config.settings import settings


class SpiderUtils:
    """Spider utility functions."""
    
    @staticmethod
    def setup_chrome_driver(headless: bool = True) -> webdriver.Chrome:
        """Setup Chrome WebDriver with optimal settings."""
        try:
            chrome_options = Options()
            if headless:
                chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
            
            # Auto download and manage ChromeDriver
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            driver.set_page_load_timeout(30)
            
            return driver
        except Exception as e:
            raise Exception(f"WebDriver initialization failed: {e}")
    
    @staticmethod
    def scroll_page(driver: webdriver.Chrome) -> None:
        """Scroll page to trigger lazy loading."""
        try:
            # Get page height
            last_height = driver.execute_script("return document.body.scrollHeight")
            
            while True:
                # Scroll to bottom
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                
                # Wait for new content to load
                time.sleep(1)
                
                # Calculate new page height
                new_height = driver.execute_script("return document.body.scrollHeight")
                
                # If page height hasn't changed, no more content
                if new_height == last_height:
                    break
                    
                last_height = new_height
                
        except Exception as e:
            print(f"Warning: Error scrolling page: {e}")
    
    @staticmethod
    def needs_javascript_rendering(response_text: str, static_links_count: int) -> bool:
        """Determine if JavaScript rendering is needed based on multiple indicators."""
        indicators = []
        
        # Indicator 1: Too few links (possibly dynamic loading)
        if static_links_count < 10:
            indicators.append("Too few links")
        
        # Indicator 2: Detect JavaScript frameworks
        js_frameworks = [
            'react', 'vue', 'angular', 'jquery', 'backbone', 'ember',
            'knockout', 'mithril', 'polymer', 'riot', 'svelte'
        ]
        
        page_text = response_text.lower()
        detected_frameworks = []
        for framework in js_frameworks:
            if framework in page_text:
                detected_frameworks.append(framework)
        
        if detected_frameworks:
            indicators.append(f"Detected JS frameworks: {', '.join(detected_frameworks)}")
        
        # Indicator 3: Detect SPA features
        spa_indicators = [
            'data-react', 'data-vue', 'ng-app', 'ng-controller',
            'x-data', 'v-if', 'v-for', '{{', '}}', 'ng-',
            'react-root', 'vue-app', 'app-root'
        ]
        
        detected_spa = []
        for indicator in spa_indicators:
            if indicator in page_text:
                detected_spa.append(indicator)
        
        if detected_spa:
            indicators.append(f"Detected SPA features: {', '.join(detected_spa[:3])}")
        
        # Indicator 4: Detect async loading patterns
        async_patterns = [
            'lazy-load', 'infinite-scroll', 'load-more', 'async',
            'dynamic-load', 'ajax-load', 'fetch(', 'axios'
        ]
        
        detected_async = []
        for pattern in async_patterns:
            if pattern in page_text:
                detected_async.append(pattern)
        
        if detected_async:
            indicators.append(f"Detected async loading: {', '.join(detected_async[:3])}")
        
        # Indicator 5: Detect modern web app features
        modern_patterns = [
            'webpack', 'bundle', 'chunk', 'module.exports',
            'import ', 'export ', 'const ', 'let ', '=>',
            'fetch(', 'promise', 'async', 'await'
        ]
        
        detected_modern = []
        for pattern in modern_patterns:
            if pattern in page_text:
                detected_modern.append(pattern)
        
        if detected_modern:
            indicators.append(f"Detected modern web app features: {', '.join(detected_modern[:3])}")
        
        # Indicator 6: Low content density (possibly dynamic loading)
        text_content = re.findall(r'[a-zA-Z\u4e00-\u9fff]+', response_text)
        text_length = sum(len(text) for text in text_content)
        
        if text_length < 1000:  # Page text content less than 1000 characters
            indicators.append("Low content density")
        
        # Comprehensive judgment
        needs_js = len(indicators) >= 2  # Need JS rendering if 2+ indicators are met
        
        return needs_js, indicators
    
    @staticmethod
    def is_anti_bot_page(response_text: str) -> bool:
        """Check if page is an anti-bot page."""
        try:
            # Check if page content contains captcha-related keywords
            content = response_text.lower()
            anti_bot_keywords = [
                'captcha', 'verify', 'verification', 'security check',
                '验证码', '验证', '安全验证', '人机验证'
            ]
            
            for keyword in anti_bot_keywords:
                if keyword in content:
                    return True
            
            # Check if page is too short (might be redirect or verification page)
            if len(response_text) < 3000:
                return True
                
            return False
        except:
            return False
    
    @staticmethod
    def merge_links(static_links: List[Dict[str, str]], js_links: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Merge static and JavaScript extracted links, removing duplicates."""
        all_links = []
        seen_urls: Set[str] = set()
        
        # Add static links first
        for link in static_links:
            if link['url'] not in seen_urls:
                all_links.append(link)
                seen_urls.add(link['url'])
        
        # Add JavaScript links (deduplicated)
        for link in js_links:
            if link['url'] not in seen_urls:
                all_links.append(link)
                seen_urls.add(link['url'])
        
        return all_links
    
    @staticmethod
    def extract_links_from_selenium(driver: webdriver.Chrome, current_url: str) -> List[Dict[str, str]]:
        """Extract links using Selenium WebDriver."""
        links = []
        
        try:
            # Extract all links
            link_elements = driver.find_elements(By.CSS_SELECTOR, 'a[href]')
            
            for link in link_elements:
                try:
                    # Extract href attribute
                    href = link.get_attribute('href')
                    if not href:
                        continue
                    
                    # Extract link text
                    text = link.text.strip()
                    if not text:
                        # If no direct text, try to get child element text
                        child_elements = link.find_elements(By.XPATH, './/*')
                        text_parts = []
                        for child in child_elements:
                            child_text = child.text.strip()
                            if child_text:
                                text_parts.append(child_text)
                        text = ' '.join(text_parts).strip()
                    
                    # Check text length
                    if text and (len(text) < 5 or len(text) > 100):
                        continue
                    
                    # Process relative URL
                    from urllib.parse import urljoin
                    absolute_url = urljoin(current_url, href)
                    
                    links.append({
                        'url': absolute_url,
                        'text': text if text else ''
                    })
                    
                except Exception as e:
                    print(f"Warning: Error processing link: {e}")
                    continue
            
        except Exception as e:
            print(f"Error extracting links with Selenium: {e}")
        
        return links
    
    @staticmethod
    def extract_links_from_scrapy(response) -> List[Dict[str, str]]:
        """Extract links using Scrapy response."""
        links = []
        current_url = response.url
        
        # Extract all a tags
        link_elements = response.css('a[href]')
        
        for link in link_elements:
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
                continue
            
            # Process relative URL
            from urllib.parse import urljoin
            absolute_url = urljoin(current_url, href)
            
            links.append({
                'url': absolute_url,
                'text': text if text else ''
            })
        
        return links

