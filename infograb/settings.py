# Scrapy settings for infograb project
#
# For simplicity, this file contains only settings considered important or
# commonly used. You can find more settings consulting the documentation:
#
#     https://docs.scrapy.org/en/latest/topics/settings.html
#     https://docs.scrapy.org/en/latest/topics/downloader-middleware.html
#     https://docs.scrapy.org/en/latest/topics/spider-middleware.html

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings

BOT_NAME = 'infograb'

SPIDER_MODULES = ['infograb.spiders']
NEWSPIDER_MODULE = 'infograb.spiders'

# Get Scrapy settings from centralized configuration
scrapy_settings = settings.get_scrapy_settings()

# Apply settings
ROBOTSTXT_OBEY = scrapy_settings['ROBOTSTXT_OBEY']
DOWNLOAD_DELAY = scrapy_settings['DOWNLOAD_DELAY']
RANDOMIZE_DOWNLOAD_DELAY = scrapy_settings['RANDOMIZE_DOWNLOAD_DELAY']
RETRY_TIMES = scrapy_settings['RETRY_TIMES']
RETRY_HTTP_CODES = scrapy_settings['RETRY_HTTP_CODES']
COOKIES_ENABLED = scrapy_settings['COOKIES_ENABLED']
RANDOM_UA_PER_PROXY = scrapy_settings['RANDOM_UA_PER_PROXY']
DEFAULT_REQUEST_HEADERS = scrapy_settings['DEFAULT_REQUEST_HEADERS']
CONCURRENT_REQUESTS = scrapy_settings['CONCURRENT_REQUESTS']
CONCURRENT_REQUESTS_PER_DOMAIN = scrapy_settings['CONCURRENT_REQUESTS_PER_DOMAIN']
AUTOTHROTTLE_ENABLED = scrapy_settings['AUTOTHROTTLE_ENABLED']
AUTOTHROTTLE_START_DELAY = scrapy_settings['AUTOTHROTTLE_START_DELAY']
AUTOTHROTTLE_MAX_DELAY = scrapy_settings['AUTOTHROTTLE_MAX_DELAY']
AUTOTHROTTLE_TARGET_CONCURRENCY = scrapy_settings['AUTOTHROTTLE_TARGET_CONCURRENCY']

# Configure item pipelines
# See https://docs.scrapy.org/en/latest/topics/item-pipeline.html
ITEM_PIPELINES = {
    'infograb.pipelines.RedisCachePipeline': 200,  # Execute first, check cache
    # 'infograb.pipelines.LinkExtractorPipeline': 300,  # Disabled, no longer save links.csv and links.json files
    'infograb.pipelines.MySQLPipeline': 400,
}

# Database and Redis settings are now handled by the centralized configuration system
# These are kept for backward compatibility but will be overridden by the config system
MYSQL_HOST = settings.MYSQL_HOST
MYSQL_PORT = settings.MYSQL_PORT
MYSQL_USER = settings.MYSQL_USER
MYSQL_PASSWORD = settings.MYSQL_PASSWORD
MYSQL_DATABASE = settings.MYSQL_DATABASE

REDIS_HOST = settings.REDIS_HOST
REDIS_PORT = settings.REDIS_PORT
REDIS_DB = settings.REDIS_DB
REDIS_PASSWORD = settings.REDIS_PASSWORD
REDIS_URL_TTL = settings.REDIS_URL_TTL
REDIS_TASK_TTL = settings.REDIS_TASK_TTL
