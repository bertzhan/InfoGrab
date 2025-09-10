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
import yaml

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from redis_config import RedisConfig
import pymysql
from datetime import datetime
from urllib.parse import urlparse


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
    """MySQL数据库存储pipeline"""
    
    def __init__(self, mysql_host, mysql_port, mysql_user, mysql_password, mysql_database):
        self.mysql_host = mysql_host
        self.mysql_port = mysql_port
        self.mysql_user = mysql_user
        self.mysql_password = mysql_password
        self.mysql_database = mysql_database
        self.connection = None
        self.cursor = None
        self.inserted_count = 0
        self.duplicate_count = 0
        self.site_config = self._load_site_config()
    
    def _load_site_config(self):
        """加载网站配置文件"""
        try:
            config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sites_config.yaml')
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    return config.get('sites', [])
            return []
        except Exception as e:
            print(f"⚠️ 加载网站配置失败: {e}")
            return []
        
    @classmethod
    def from_crawler(cls, crawler):
        """从settings中获取数据库配置"""
        return cls(
            mysql_host=crawler.settings.get('MYSQL_HOST', 'localhost'),
            mysql_port=crawler.settings.getint('MYSQL_PORT', 3306),
            mysql_user=crawler.settings.get('MYSQL_USER', 'root'),
            mysql_password=crawler.settings.get('MYSQL_PASSWORD', ''),
            mysql_database=crawler.settings.get('MYSQL_DATABASE', 'infograb_db')
        )
    
    def open_spider(self, spider):
        """爬虫开始时连接数据库"""
        try:
            self.connection = pymysql.connect(
                host=self.mysql_host,
                port=self.mysql_port,
                user=self.mysql_user,
                password=self.mysql_password,
                database=self.mysql_database,
                charset='utf8mb4',
                autocommit=False
            )
            self.cursor = self.connection.cursor()
            spider.logger.info(f'成功连接到MySQL数据库: {self.mysql_database}')
            
            # 记录爬取任务开始
            self._record_crawl_task_start(spider)
            
        except Exception as e:
            spider.logger.error(f'连接MySQL数据库失败: {e}')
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
        """记录爬取任务开始"""
        try:
            if not self.connection or not self.cursor:
                return
            
            # 从spider获取任务信息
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
            spider.logger.error(f'记录爬取任务开始失败: {e}')
    
    def _record_crawl_task_end(self, spider):
        """记录爬取任务结束"""
        try:
            if not self.connection or not self.cursor:
                return
            
            # 更新任务状态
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
            spider.logger.error(f'记录爬取任务结束失败: {e}')
    
    def process_item(self, item, spider):
        """处理每个item，存储到MySQL数据库"""
        adapter = ItemAdapter(item)
        
        # 提取数据
        url = adapter.get('url', '').strip()
        text = adapter.get('text', '').strip()
        source_url = adapter.get('source_url', '').strip()
        
        if not url:
            return item
        
        # 从source_url提取来源网站名称
        source = self._extract_source_name(source_url)
        
        try:
            # 检查连接是否有效
            if not self.connection or not self.cursor:
                spider.logger.warning("数据库连接已断开，尝试重新连接")
                self.open_spider(spider)
            
            # 插入数据，使用ON DUPLICATE KEY UPDATE避免重复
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
            
            # 检查是否是新插入的记录
            if self.cursor.rowcount == 1:
                self.inserted_count += 1
            elif self.cursor.rowcount == 2:
                self.duplicate_count += 1
            
            # 每50条记录提交一次（减少提交频率）
            if (self.inserted_count + self.duplicate_count) % 50 == 0:
                self.connection.commit()
                spider.logger.info(f'已提交 {self.inserted_count + self.duplicate_count} 条记录到数据库')
                
        except Exception as e:
            spider.logger.error(f'存储数据到MySQL失败: {e}, URL: {url}')
            try:
                if self.connection:
                    self.connection.rollback()
            except:
                pass
        
        return item
    
    def _extract_source_name(self, source_url):
        """从配置文件或URL中提取网站名称"""
        if not source_url:
            return 'Unknown'
        
        # 首先尝试从配置文件中匹配
        try:
            parsed = urlparse(source_url)
            source_domain = parsed.netloc.lower()
            
            # 移除www前缀和端口号进行匹配
            if source_domain.startswith('www.'):
                source_domain = source_domain[4:]
            if ':' in source_domain:
                source_domain = source_domain.split(':')[0]
            
            # 在配置文件中查找匹配的网站
            for site in self.site_config:
                site_url = site.get('url', '')
                if site_url:
                    site_parsed = urlparse(site_url)
                    site_domain = site_parsed.netloc.lower()
                    
                    # 移除www前缀和端口号
                    if site_domain.startswith('www.'):
                        site_domain = site_domain[4:]
                    if ':' in site_domain:
                        site_domain = site_domain.split(':')[0]
                    
                    # 如果域名匹配，返回配置的名称
                    if source_domain == site_domain:
                        return site.get('name', site_domain)
            
            # 如果没有在配置文件中找到，返回域名
            return source_domain
            
        except Exception as e:
            print(f"⚠️ 提取网站名称失败: {e}")
            return 'Unknown'


class RedisCachePipeline:
    """Redis缓存Pipeline - 用于缓存已处理的URL，避免重复处理"""
    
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
