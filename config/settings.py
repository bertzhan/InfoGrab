"""
Centralized settings configuration for InfoGrab project.
"""

import os
from typing import Dict, Any, Optional
from pathlib import Path


class Settings:
    """Centralized settings management."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self._load_environment_variables()
    
    def _load_environment_variables(self) -> None:
        """Load configuration from environment variables."""
        # Database settings
        self.MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
        self.MYSQL_PORT = int(os.getenv('MYSQL_PORT', '3306'))
        self.MYSQL_USER = os.getenv('MYSQL_USER', 'admin')
        self.MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'Smopvoke@votoka3')
        self.MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'infograb_db')
        
        # Redis settings
        self.REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
        self.REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
        self.REDIS_DB = int(os.getenv('REDIS_DB', '0'))
        self.REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', None)
        self.REDIS_URL_TTL = int(os.getenv('REDIS_URL_TTL', '604800'))  # 7 days
        self.REDIS_TASK_TTL = int(os.getenv('REDIS_TASK_TTL', '2592000'))  # 30 days
        
        # Scrapy settings
        self.DOWNLOAD_DELAY = int(os.getenv('DOWNLOAD_DELAY', '3'))
        self.RANDOMIZE_DOWNLOAD_DELAY = float(os.getenv('RANDOMIZE_DOWNLOAD_DELAY', '0.5'))
        self.RETRY_TIMES = int(os.getenv('RETRY_TIMES', '3'))
        self.CONCURRENT_REQUESTS = int(os.getenv('CONCURRENT_REQUESTS', '16'))
        
        # Spider settings
        self.DEFAULT_WAIT_TIME = int(os.getenv('DEFAULT_WAIT_TIME', '3'))
        self.DEFAULT_HEADLESS = os.getenv('DEFAULT_HEADLESS', 'true').lower() == 'true'
        self.DEFAULT_FETCH_TITLES = os.getenv('DEFAULT_FETCH_TITLES', 'true').lower() == 'true'
        
        # File paths
        self.SITES_CONFIG_PATH = self.project_root / 'sites_config.yaml'
        self.DATABASE_SETUP_PATH = self.project_root / 'database_setup.sql'
        self.EXPORT_DIR = self.project_root / 'InfoLog' / 'log'
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration dictionary."""
        return {
            'host': self.MYSQL_HOST,
            'port': self.MYSQL_PORT,
            'user': self.MYSQL_USER,
            'password': self.MYSQL_PASSWORD,
            'database': self.MYSQL_DATABASE,
            'charset': 'utf8mb4'
        }
    
    def get_redis_config(self) -> Dict[str, Any]:
        """Get Redis configuration dictionary."""
        return {
            'host': self.REDIS_HOST,
            'port': self.REDIS_PORT,
            'db': self.REDIS_DB,
            'password': self.REDIS_PASSWORD,
            'decode_responses': True,
            'socket_connect_timeout': 5,
            'socket_timeout': 5,
            'retry_on_timeout': True
        }
    
    def get_scrapy_settings(self) -> Dict[str, Any]:
        """Get Scrapy settings dictionary."""
        return {
            'DOWNLOAD_DELAY': self.DOWNLOAD_DELAY,
            'RANDOMIZE_DOWNLOAD_DELAY': self.RANDOMIZE_DOWNLOAD_DELAY,
            'RETRY_TIMES': self.RETRY_TIMES,
            'CONCURRENT_REQUESTS': self.CONCURRENT_REQUESTS,
            'CONCURRENT_REQUESTS_PER_DOMAIN': self.CONCURRENT_REQUESTS,
            'AUTOTHROTTLE_ENABLED': True,
            'AUTOTHROTTLE_START_DELAY': 1,
            'AUTOTHROTTLE_MAX_DELAY': 60,
            'AUTOTHROTTLE_TARGET_CONCURRENCY': 1.0,
            'ROBOTSTXT_OBEY': False,
            'COOKIES_ENABLED': True,
            'RANDOM_UA_PER_PROXY': True,
            'RETRY_HTTP_CODES': [500, 502, 503, 504, 522, 524, 408, 429],
            'DEFAULT_REQUEST_HEADERS': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
        }


# Global settings instance
settings = Settings()

