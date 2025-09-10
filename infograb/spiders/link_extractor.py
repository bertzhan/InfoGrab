import scrapy
from urllib.parse import urljoin, urlparse
from infograb.items import LinkItem
import yaml
import os
from redis_config import RedisConfig


class LinkExtractorSpider(scrapy.Spider):
    name = 'link_extractor'
    
    # 允许处理反爬虫状态码
    handle_httpstatus_list = [401, 403, 429, 503]
    
    def __init__(self, url=None, fetch_titles=True, *args, **kwargs):
        super(LinkExtractorSpider, self).__init__(*args, **kwargs)
        if url:
            # 标准化URL，如果没有协议前缀则自动添加https://
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            self.start_urls = [url]
        else:
            self.start_urls = ['https://example.com']  # 默认URL
        
        self.fetch_titles = fetch_titles.lower() == 'true' if isinstance(fetch_titles, str) else fetch_titles
        
        # 加载网站配置
        self.site_config = self._load_site_config()
        
        # 反爬虫检测状态
        self.blocked_domains = set()  # 被阻止的域名
        self.anti_crawler_codes = {401, 403, 429, 503}  # 反爬虫状态码
        self.should_stop_processing = False  # 是否应该停止处理当前页面的链接
        
        # 初始化Redis缓存
        self.redis_config = RedisConfig()
        if not self.redis_config.test_connection():
            self.logger.warning("⚠️ Redis连接失败，将跳过缓存检查")
            self.redis_config = None
    
    def _is_domain_blocked(self, url):
        """检查域名是否被反爬虫机制阻止"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # 移除www前缀和端口号
            if domain.startswith('www.'):
                domain = domain[4:]
            if ':' in domain:
                domain = domain.split(':')[0]
            return domain in self.blocked_domains
        except Exception:
            return False
    
    def _block_domain(self, url):
        """将域名标记为被阻止"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # 移除www前缀和端口号
            if domain.startswith('www.'):
                domain = domain[4:]
            if ':' in domain:
                domain = domain.split(':')[0]
            self.blocked_domains.add(domain)
            self.logger.warning(f"🚫 域名 {domain} 被标记为反爬虫阻止，将跳过该域名的所有后续URL")
        except Exception as e:
            self.logger.warning(f"标记域名失败: {e}")

    def parse(self, response):
        """
        解析页面，提取所有href链接和对应的文本
        """
        # 检查是否遇到反爬虫响应
        if response.status in self.anti_crawler_codes:
            self.logger.warning(f"🚫 检测到反爬虫响应 {response.status}，停止处理该域名: {response.url}")
            self._block_domain(response.url)
            return
        
        # 获取当前页面的URL
        current_url = response.url
        
        # 提取所有a标签
        links = response.css('a[href]')
        
        # 重置停止处理标志
        self.should_stop_processing = False
        
        for link in links:
            # 检查是否应该停止处理
            if self.should_stop_processing:
                self.logger.info("🚫 检测到反爬虫页面，停止处理当前页面的剩余链接")
                break
            # 提取href属性
            href = link.css('::attr(href)').get()
            if not href:
                continue
            
            # 提取链接文本
            text = link.css('::text').get()
            if text:
                text = text.strip()
            else:
                # 如果没有直接文本，尝试获取子元素的文本
                text = ''.join(link.css('*::text').getall()).strip()
            
            # 检查文本长度，如果小于5个字符或超过100个字符则跳过处理
            # 对于学术论文标题，允许更长的长度
            if text and (len(text) < 5 or len(text) > 100):
                if len(text) < 5:
                    self.logger.debug(f"链接文本过短({len(text)}字符)，跳过处理: {text}")
                else:
                    self.logger.debug(f"链接文本过长({len(text)}字符)，跳过处理: {text[:50]}...")
                continue
            
            # 处理相对URL
            absolute_url = urljoin(current_url, href)
            
            # 检查域名是否被阻止
            if self._is_domain_blocked(absolute_url):
                self.logger.debug(f"域名已被阻止，跳过URL: {absolute_url}")
                continue
            
            # 应用URL模式过滤
            if not self._should_include_url(absolute_url):
                continue
            
            # 检查Redis缓存，如果URL已缓存则跳过
            if self.redis_config and self.redis_config.is_url_cached(absolute_url):
                self.logger.debug(f"🔄 URL已缓存，跳过处理: {absolute_url}")
                continue
            
            # 创建item
            item = LinkItem()
            item['url'] = absolute_url
            item['text'] = text if text else ''
            item['source_url'] = current_url
            
            # 如果text为空且启用了title获取功能，则请求获取title
            if not item['text'] and self.fetch_titles:
                yield scrapy.Request(
                    url=item['url'],
                    callback=self.parse_title,
                    meta={'item': item},
                    dont_filter=True
                )
            else:
                yield item
        
        self.logger.info(f'从 {current_url} 提取了 {len(links)} 个链接')
    
    def parse_title(self, response):
        """
        解析页面title，用于填充空的链接文本
        """
        # 检查是否遇到反爬虫响应
        if response.status in self.anti_crawler_codes:
            self.logger.warning(f"🚫 检测到反爬虫响应 {response.status}，停止处理该域名: {response.url}")
            self._block_domain(response.url)
            # 设置停止处理标志，让主循环跳出
            self.should_stop_processing = True
            return
        
        item = response.meta['item']
        
        try:
            # 尝试从head中获取title
            title = response.css('head title::text').get()
            
            if title:
                title = title.strip()
                if title:
                    # 检查标题长度，对于学术论文标题允许更长的长度
                    if len(title) < 5 or len(title) > 100:
                        if len(title) < 5:
                            self.logger.debug(f"标题过短({len(title)}字符)，跳过处理: {title}")
                        else:
                            self.logger.debug(f"标题过长({len(title)}字符)，跳过处理: {title[:50]}...")
                        return  # 跳过这个item，不yield
                    
                    item['text'] = title
                    self.logger.debug(f"获取到title: {title[:50]}...")
                else:
                    # 如果title为空，尝试从h1标签获取
                    h1_text = response.css('h1::text').get()
                    if h1_text:
                        h1_text = h1_text.strip()
                        # 检查h1文本长度，对于学术论文标题允许更长的长度
                        if len(h1_text) > 100:
                            self.logger.debug(f"H1文本过长({len(h1_text)}字符)，跳过处理: {h1_text[:50]}...")
                            return  # 跳过这个item，不yield
                        
                        item['text'] = h1_text
                        self.logger.debug(f"使用h1作为title: {h1_text[:50]}...")
                    else:
                        # 如果h1也没有，跳过处理这条数据
                        self.logger.debug(f"无法获取标题，跳过处理: {response.url}")
                        return  # 跳过这个item，不yield
            else:
                # 如果没有title，尝试其他方式获取文本
                h1_text = response.css('h1::text').get()
                if h1_text:
                    h1_text = h1_text.strip()
                    # 检查h1文本长度
                    if len(h1_text) > 50:
                        self.logger.debug(f"H1文本过长({len(h1_text)}字符)，跳过处理: {h1_text[:50]}...")
                        return  # 跳过这个item，不yield
                    
                    item['text'] = h1_text
                else:
                    # 如果确实没有标题，跳过处理这条数据
                    self.logger.debug(f"无法获取标题，跳过处理: {response.url}")
                    return  # 跳过这个item，不yield
                    
        except Exception as e:
            self.logger.warning(f"获取title时出错: {e}")
            self.logger.debug(f"获取标题出错，跳过处理: {response.url}")
            return  # 跳过这个item，不yield
        
        yield item
    
    def _load_site_config(self):
        """加载网站配置文件"""
        try:
            config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'sites_config.yaml')
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    return config.get('sites', [])
            return []
        except Exception as e:
            self.logger.warning(f"加载网站配置失败: {e}")
            return []
    
    def _get_site_pattern(self, url):
        """根据URL获取对应的网站模式"""
        try:
            parsed = urlparse(url)
            source_domain = parsed.netloc.lower()
            
            # 移除www前缀和端口号进行匹配
            if source_domain.startswith('www.'):
                source_domain = source_domain[4:]
            if ':' in source_domain:
                source_domain = source_domain.split(':')[0]
            
            for site in self.site_config:
                site_url = site.get('url', '')
                if site_url:
                    site_parsed = urlparse(site_url)
                    site_domain = site_parsed.netloc.lower()
                    if site_domain.startswith('www.'):
                        site_domain = site_domain[4:]
                    if ':' in site_domain:
                        site_domain = site_domain.split(':')[0]
                    
                    if source_domain == site_domain:
                        return site.get('pattern', '')
            
            return ''  # 如果没有找到匹配的配置，返回空字符串（接受所有URL）
        except Exception as e:
            self.logger.warning(f"获取网站模式失败: {e}")
            return ''
    
    def _should_include_url(self, url):
        """判断URL是否应该被包含（基于域名和模式过滤）"""
        # 获取当前爬取的网站域名
        current_domain = self._get_current_site_domain()
        if not current_domain:
            # 如果无法获取当前域名，接受所有URL
            return True
        
        # 检查URL是否属于当前爬取的网站域名
        if not self._is_same_domain(url, current_domain):
            self.logger.debug(f"URL域名不匹配，跳过处理: {url}")
            return False
        
        # 如果URL属于当前域名，检查是否有pattern限制
        pattern = self._get_site_pattern(url)
        if pattern:
            # 检查URL是否包含指定的模式
            return pattern in url
        else:
            # 如果没有pattern限制，接受该域名下的所有URL
            return True
    
    def _get_current_site_domain(self):
        """获取当前爬取的网站域名"""
        try:
            if self.start_urls:
                parsed = urlparse(self.start_urls[0])
                domain = parsed.netloc.lower()
                # 移除www前缀和端口号
                if domain.startswith('www.'):
                    domain = domain[4:]
                if ':' in domain:
                    domain = domain.split(':')[0]
                return domain
            return None
        except Exception as e:
            self.logger.warning(f"获取当前网站域名失败: {e}")
            return None
    
    def _is_same_domain(self, url, target_domain):
        """检查URL是否属于目标域名"""
        try:
            parsed = urlparse(url)
            url_domain = parsed.netloc.lower()
            # 移除www前缀和端口号
            if url_domain.startswith('www.'):
                url_domain = url_domain[4:]
            if ':' in url_domain:
                url_domain = url_domain.split(':')[0]
            
            return url_domain == target_domain
        except Exception as e:
            self.logger.warning(f"检查域名匹配失败: {e}")
            return False
