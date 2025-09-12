# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
from itemadapter import ItemAdapter
import json
import csv
import os
import sys
from datetime import datetime
from scrapy.exceptions import DropItem

# Add project root directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DatabaseConfig, RedisConfig
from utils.url_utils import URLUtils


class LinkExtractorPipeline:
    def __init__(self):
        self.links = []
        
    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        self.links.append({
            'url': adapter.get('url'),
            'text': adapter.get('text'),
            'source_url': adapter.get('source_url')
        })
        return item
    
    def close_spider(self, spider):
        # 保存为JSON文件
        with open('links.json', 'w', encoding='utf-8') as f:
            json.dump(self.links, f, ensure_ascii=False, indent=2)
        
        # 保存为CSV文件
        if self.links:
            with open('links.csv', 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['url', 'text', 'source_url'])
                writer.writeheader()
                writer.writerows(self.links)
        
        spider.logger.info(f'已提取 {len(self.links)} 个链接，保存到 links.json 和 links.csv')


class MySQLPipeline:
    """MySQL database storage pipeline"""
    
    def __init__(self):
        self.db_config = DatabaseConfig()
        self.connection = None
        self.cursor = None
        self.inserted_count = 0
        self.duplicate_count = 0
        
    @classmethod
    def from_crawler(cls, crawler):
        """Get database configuration from settings"""
        return cls()
    
    def open_spider(self, spider):
        """Connect to database when spider starts"""
        try:
            self.connection = self.db_config.get_connection()
            self.cursor = self.connection.cursor()
            spider.logger.info(f'Successfully connected to MySQL database: {self.db_config.config["database"]}')
            
            # Record crawl task start
            self._record_crawl_task_start(spider)
            
        except Exception as e:
            spider.logger.error(f'Failed to connect to MySQL database: {e}')
            raise
    
    def close_spider(self, spider):
        """爬虫结束时关闭数据库连接"""
        try:
            # 提交所有未提交的数据
            if self.connection and self.cursor:
                self.connection.commit()
                spider.logger.info(f'最终提交: 新增 {self.inserted_count} 条，重复 {self.duplicate_count} 条')
        except Exception as e:
            spider.logger.error(f'最终提交失败: {e}')
        
        # 记录爬取任务结束
        self._record_crawl_task_end(spider)
        
        # 关闭连接
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        
        spider.logger.info(f'MySQL存储完成: 新增 {self.inserted_count} 条，重复 {self.duplicate_count} 条')
    
    def _record_crawl_task_start(self, spider):
        """Record crawl task start"""
        try:
            if not self.connection or not self.cursor:
                return
            
            # Get task information from spider
            task_name = getattr(spider, 'name', 'unknown_spider')
            source_url = getattr(spider, 'start_urls', [''])[0] if hasattr(spider, 'start_urls') else ''
            crawl_mode = getattr(spider, 'crawl_mode', 'smart')
            
            sql = """
            INSERT INTO crawl_tasks (task_name, source_url, crawl_mode, status, start_time)
            VALUES (%s, %s, %s, %s, %s)
            """
            
            self.cursor.execute(sql, (task_name, source_url, crawl_mode, 'running', datetime.now()))
            self.connection.commit()
            
        except Exception as e:
            spider.logger.error(f'Failed to record crawl task start: {e}')
    
    def _record_crawl_task_end(self, spider):
        """Record crawl task end"""
        try:
            if not self.connection or not self.cursor:
                return
            
            # Update task status
            task_name = getattr(spider, 'name', 'unknown_spider')
            total_links = self.inserted_count + self.duplicate_count
            
            sql = """
            UPDATE crawl_tasks 
            SET status = %s, links_count = %s, end_time = %s
            WHERE task_name = %s AND status = 'running'
            ORDER BY start_time DESC LIMIT 1
            """
            
            self.cursor.execute(sql, ('completed', total_links, datetime.now(), task_name))
            self.connection.commit()
            
        except Exception as e:
            spider.logger.error(f'Failed to record crawl task end: {e}')
    
    def process_item(self, item, spider):
        """Process each item and store in MySQL database"""
        adapter = ItemAdapter(item)
        
        # Extract data
        url = adapter.get('url', '').strip()
        text = adapter.get('text', '').strip()
        source_url = adapter.get('source_url', '').strip()
        
        if not url:
            return item
        
        # Extract source website name from source_url
        source = URLUtils.extract_source_name(source_url)
        
        try:
            # Check if connection is valid
            if not self.connection or not self.cursor:
                spider.logger.warning("Database connection lost, attempting to reconnect")
                self.open_spider(spider)
            
            # Insert data, use ON DUPLICATE KEY UPDATE to avoid duplicates
            sql = """
            INSERT INTO news_links (url, text, source, source_url, created_at)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                text = VALUES(text),
                source = VALUES(source),
                source_url = VALUES(source_url),
                updated_at = CURRENT_TIMESTAMP
            """
            
            self.cursor.execute(sql, (url, text, source, source_url, datetime.now()))
            
            # Check if it's a new insert
            if self.cursor.rowcount == 1:
                self.inserted_count += 1
            elif self.cursor.rowcount == 2:
                self.duplicate_count += 1
            
            # Commit every 50 records (reduce commit frequency)
            if (self.inserted_count + self.duplicate_count) % 50 == 0:
                self.connection.commit()
                spider.logger.info(f'Committed {self.inserted_count + self.duplicate_count} records to database')
                
        except Exception as e:
            spider.logger.error(f'Failed to store data to MySQL: {e}, URL: {url}')
            try:
                if self.connection:
                    self.connection.rollback()
            except:
                pass
        
        return item


class RedisCachePipeline:
    """Redis cache pipeline - for caching processed URLs to avoid duplicate processing"""
    
    def __init__(self):
        self.redis_config = RedisConfig()
        self.cached_count = 0
        self.new_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
    
    def open_spider(self, spider):
        """爬虫开始时初始化Redis连接"""
        spider.logger.info("🔗 初始化Redis缓存连接...")
        
        if not self.redis_config.test_connection():
            spider.logger.warning("⚠️ Redis连接失败，将跳过缓存功能")
            self.redis_config = None
        else:
            spider.logger.info("✅ Redis缓存连接成功")
    
    def process_item(self, item, spider):
        """处理每个item，检查URL是否已缓存"""
        if self.redis_config is None:
            # Redis不可用，直接返回item
            return item
        
        adapter = ItemAdapter(item)
        url = adapter.get('url', '').strip()
        
        if not url:
            return item
        
        try:
            # 检查URL是否已缓存
            if self.redis_config.is_url_cached(url):
                self.cached_count += 1
                self.cache_hits += 1
                spider.logger.debug(f"🔄 URL已缓存，跳过处理: {url}")
                
                # 抛出DropItem异常表示丢弃这个item，不进行后续处理
                raise DropItem(f"URL已缓存，跳过处理: {url}")
            else:
                # URL未缓存，进行缓存并继续处理
                self.new_count += 1
                self.cache_misses += 1
                
                # 缓存URL信息
                cache_data = {
                    'text': adapter.get('text', ''),
                    'source_url': adapter.get('source_url', ''),
                    'crawled_at': datetime.now().isoformat()
                }
                self.redis_config.cache_url(url, cache_data)
                
                spider.logger.debug(f"💾 新URL已缓存: {url}")
                return item
                
        except Exception as e:
            spider.logger.error(f"Redis缓存处理失败: {e}")
            # 出错时继续处理，不阻塞爬取
            return item
    
    def close_spider(self, spider):
        """爬虫结束时输出缓存统计"""
        if self.redis_config is None:
            return
        
        total_processed = self.cached_count + self.new_count
        if total_processed > 0:
            cache_hit_rate = (self.cache_hits / total_processed) * 100
            spider.logger.info(f"📊 Redis缓存统计:")
            spider.logger.info(f"   - 总处理: {total_processed} 个URL")
            spider.logger.info(f"   - 缓存命中: {self.cache_hits} 个 ({cache_hit_rate:.1f}%)")
            spider.logger.info(f"   - 新URL: {self.new_count} 个")
            spider.logger.info(f"   - 跳过重复: {self.cached_count} 个")
        
        # 获取缓存统计信息
        stats = self.redis_config.get_cache_stats()
        if stats:
            spider.logger.info(f"📈 Redis缓存状态: {stats['url_cache_count']} 个URL缓存")