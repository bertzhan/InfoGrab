"""
URL utility functions.
"""

from urllib.parse import urlparse, urljoin
from typing import Optional, List, Dict, Any
import yaml
from pathlib import Path

from config.settings import settings


class URLUtils:
    """URL utility functions."""
    
    @staticmethod
    def normalize_url(url: str) -> str:
        """Normalize URL by adding protocol if missing."""
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url
    
    @staticmethod
    def extract_domain(url: str) -> Optional[str]:
        """Extract domain from URL."""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # Remove www prefix and port number
            if domain.startswith('www.'):
                domain = domain[4:]
            if ':' in domain:
                domain = domain.split(':')[0]
            return domain
        except Exception:
            return None
    
    @staticmethod
    def is_same_domain(url1: str, url2: str) -> bool:
        """Check if two URLs belong to the same domain."""
        domain1 = URLUtils.extract_domain(url1)
        domain2 = URLUtils.extract_domain(url2)
        return domain1 is not None and domain1 == domain2
    
    @staticmethod
    def is_absolute_url(url: str) -> bool:
        """Check if URL is absolute."""
        return url.startswith(('http://', 'https://'))
    
    @staticmethod
    def make_absolute_url(base_url: str, relative_url: str) -> str:
        """Convert relative URL to absolute URL."""
        return urljoin(base_url, relative_url)
    
    @staticmethod
    def is_valid_url(url: str) -> bool:
        """Check if URL is valid."""
        try:
            parsed = urlparse(url)
            return bool(parsed.netloc and parsed.scheme)
        except Exception:
            return False
    
    @staticmethod
    def load_site_config() -> List[Dict[str, Any]]:
        """Load site configuration from YAML file."""
        try:
            config_path = settings.SITES_CONFIG_PATH
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    return config.get('sites', [])
            return []
        except Exception as e:
            print(f"⚠️ 加载网站配置失败: {e}")
            return []
    
    @staticmethod
    def get_site_pattern(url: str) -> str:
        """Get site pattern for URL based on configuration."""
        try:
            site_config = URLUtils.load_site_config()
            source_domain = URLUtils.extract_domain(url)
            
            if not source_domain:
                return ''
            
            for site in site_config:
                site_url = site.get('url', '')
                if site_url:
                    site_domain = URLUtils.extract_domain(site_url)
                    if source_domain == site_domain:
                        return site.get('pattern', '')
            
            return ''  # If no matching config found, return empty string
        except Exception as e:
            print(f"⚠️ 获取网站模式失败: {e}")
            return ''
    
    @staticmethod
    def should_include_url(url: str, current_domain: Optional[str] = None) -> bool:
        """Check if URL should be included based on domain and pattern filtering."""
        if not current_domain:
            return True
        
        # Check if URL belongs to current domain
        if not URLUtils.is_same_domain(url, f"https://{current_domain}"):
            return False
        
        # If URL belongs to current domain, check if there's pattern restriction
        pattern = URLUtils.get_site_pattern(url)
        if pattern:
            return pattern in url
        else:
            return True
    
    @staticmethod
    def extract_source_name(source_url: str) -> str:
        """Extract source name from URL or configuration."""
        if not source_url:
            return 'Unknown'
        
        try:
            site_config = URLUtils.load_site_config()
            source_domain = URLUtils.extract_domain(source_url)
            
            if not source_domain:
                return 'Unknown'
            
            # First try to match from configuration file
            for site in site_config:
                site_url = site.get('url', '')
                if site_url:
                    site_domain = URLUtils.extract_domain(site_url)
                    if source_domain == site_domain:
                        return site.get('name', site_domain)
            
            # If not found in config, return domain
            return source_domain
            
        except Exception as e:
            print(f"⚠️ 提取网站名称失败: {e}")
            return 'Unknown'

