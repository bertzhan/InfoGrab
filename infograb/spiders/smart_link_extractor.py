import scrapy
from urllib.parse import urljoin, urlparse
from infograb.items import LinkItem
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import re
import yaml
import os
from scrapy.exceptions import DropItem
from config.redis_config import RedisConfig


class SmartLinkExtractorSpider(scrapy.Spider):
    name = 'smart_link_extractor'
    
    # 允许处理反爬虫状态码
    handle_httpstatus_list = [401, 403, 429, 503]
    
    def __init__(self, url=None, wait_time=3, headless=True, fetch_titles=True, *args, **kwargs):
        super(SmartLinkExtractorSpider, self).__init__(*args, **kwargs)
        if url:
            # 标准化URL，如果没有协议前缀则自动添加https://
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            self.start_urls = [url]
        else:
            self.start_urls = ['https://example.com']  # 默认URL
        
        self.wait_time = int(wait_time)  # 等待JavaScript加载的时间
        self.headless = headless.lower() == 'true' if isinstance(headless, str) else headless
        self.fetch_titles = fetch_titles.lower() == 'true' if isinstance(fetch_titles, str) else fetch_titles
        self.driver = None
        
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
        智能解析页面：先尝试静态解析，如果内容不足则使用JavaScript渲染
        """
        # 检查是否遇到反爬虫响应
        if response.status in self.anti_crawler_codes:
            self.logger.warning(f"🚫 检测到反爬虫响应 {response.status}，停止处理该域名: {response.url}")
            self._block_domain(response.url)
            return
        
        # 重置停止处理标志
        self.should_stop_processing = False
        
        current_url = response.url
        self.logger.info(f"开始智能解析: {current_url}")
        
        # 第一步：尝试静态解析
        static_links = self._extract_static_links(response)
        self.logger.info(f"静态解析获得 {len(static_links)} 个链接")
        
        # 第二步：判断是否需要JavaScript渲染
        needs_js = self._needs_javascript_rendering(response, static_links)
        
        if needs_js:
            self.logger.info("检测到需要JavaScript渲染，切换到动态模式")
            # 使用JavaScript渲染
            js_links = self._extract_js_links(current_url)
            self.logger.info(f"JavaScript渲染获得 {len(js_links)} 个链接")
            
            # 合并结果，去重
            all_links = self._merge_links(static_links, js_links)
            self.logger.info(f"合并后总共 {len(all_links)} 个链接")
        else:
            self.logger.info("静态解析已足够，无需JavaScript渲染")
            all_links = static_links
        
        # 输出结果
        for link_data in all_links:
            # 检查是否应该停止处理
            if self.should_stop_processing:
                self.logger.info("🚫 检测到反爬虫页面，停止处理当前页面的剩余链接")
                break
            
            # 检查Redis缓存，如果URL已缓存则跳过
            if self.redis_config and self.redis_config.is_url_cached(link_data['url']):
                self.logger.debug(f"🔄 URL已缓存，跳过处理: {link_data['url']}")
                continue
                
            item = LinkItem()
            item['url'] = link_data['url']
            item['text'] = link_data['text']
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
    
    def _extract_static_links(self, response):
        """静态解析提取链接"""
        links = []
        current_url = response.url
        
        # 提取所有a标签
        link_elements = response.css('a[href]')
        
        # 重置停止处理标志
        self.should_stop_processing = False
        
        for link in link_elements:
            # 检查是否应该停止处理
            if self.should_stop_processing:
                self.logger.info("🚫 检测到反爬虫页面，停止处理当前页面的剩余链接")
                break
            # 提取href属性
            href = link.css('::attr(href)').get()
            if not href:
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
            
            # 提取链接文本
            text = link.css('::text').get()
            if text:
                text = text.strip()
            else:
                # 如果没有直接文本，尝试获取子元素的文本
                text = ''.join(link.css('*::text').getall()).strip()
            
            # 检查文本长度，如果小于5个字符或超过50个字符则跳过处理
            if text and (len(text) < 5 or len(text) > 50):
                if len(text) < 5:
                    self.logger.debug(f"链接文本过短({len(text)}字符)，跳过处理: {text}")
                else:
                    self.logger.debug(f"链接文本过长({len(text)}字符)，跳过处理: {text[:50]}...")
                continue
            
            links.append({
                'url': absolute_url,
                'text': text if text else ''
            })
        
        return links
    
    def _needs_javascript_rendering(self, response, static_links):
        """
        判断是否需要JavaScript渲染
        基于多个指标进行智能判断
        """
        indicators = []
        
        # 指标1：链接数量过少（可能是动态加载）
        if len(static_links) < 10:
            indicators.append("链接数量过少")
            self.logger.info(f"指标1: 链接数量过少 ({len(static_links)} < 10)")
        
        # 指标2：检测到JavaScript框架
        js_frameworks = [
            'react', 'vue', 'angular', 'jquery', 'backbone', 'ember',
            'knockout', 'mithril', 'polymer', 'riot', 'svelte'
        ]
        
        page_text = response.text.lower()
        detected_frameworks = []
        for framework in js_frameworks:
            if framework in page_text:
                detected_frameworks.append(framework)
        
        if detected_frameworks:
            indicators.append(f"检测到JavaScript框架: {', '.join(detected_frameworks)}")
            self.logger.info(f"指标2: 检测到JavaScript框架: {', '.join(detected_frameworks)}")
        
        # 指标3：检测到SPA特征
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
            indicators.append(f"检测到SPA特征: {', '.join(detected_spa[:3])}")
            self.logger.info(f"指标3: 检测到SPA特征: {', '.join(detected_spa[:3])}")
        
        # 指标4：检测到异步加载模式
        async_patterns = [
            'lazy-load', 'infinite-scroll', 'load-more', 'async',
            'dynamic-load', 'ajax-load', 'fetch(', 'axios'
        ]
        
        detected_async = []
        for pattern in async_patterns:
            if pattern in page_text:
                detected_async.append(pattern)
        
        if detected_async:
            indicators.append(f"检测到异步加载: {', '.join(detected_async[:3])}")
            self.logger.info(f"指标4: 检测到异步加载: {', '.join(detected_async[:3])}")
        
        # 指标5：检测到现代Web应用特征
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
            indicators.append(f"检测到现代Web应用特征: {', '.join(detected_modern[:3])}")
            self.logger.info(f"指标5: 检测到现代Web应用特征: {', '.join(detected_modern[:3])}")
        
        # 指标6：页面内容密度低（可能是动态加载）
        text_content = response.css('::text').getall()
        text_length = sum(len(text.strip()) for text in text_content if text.strip())
        
        if text_length < 1000:  # 页面文本内容少于1000字符
            indicators.append("页面内容密度低")
            self.logger.info(f"指标6: 页面内容密度低 ({text_length} < 1000)")
        
        # 综合判断
        needs_js = len(indicators) >= 2  # 满足2个或以上指标则认为需要JavaScript渲染
        
        if needs_js:
            self.logger.info(f"判断结果: 需要JavaScript渲染 (满足 {len(indicators)} 个指标)")
            for indicator in indicators:
                self.logger.info(f"  - {indicator}")
        else:
            self.logger.info(f"判断结果: 无需JavaScript渲染 (仅满足 {len(indicators)} 个指标)")
        
        return needs_js
    
    def _extract_js_links(self, url):
        """使用JavaScript渲染提取链接"""
        links = []
        
        try:
            # 初始化WebDriver
            self._setup_driver()
            
            # 加载页面
            self.driver.get(url)
            
            # 等待页面加载完成
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # 额外等待JavaScript执行
            time.sleep(self.wait_time)
            
            # 滚动页面以触发懒加载
            self._scroll_page()
            
            # 提取所有链接
            link_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href]')
            
            # 重置停止处理标志
            self.should_stop_processing = False
            
            for link in link_elements:
                # 检查是否应该停止处理
                if self.should_stop_processing:
                    self.logger.info("🚫 检测到反爬虫页面，停止处理当前页面的剩余链接")
                    break
                try:
                    # 提取href属性
                    href = link.get_attribute('href')
                    if not href:
                        continue
                    
                    # 处理相对URL
                    absolute_url = urljoin(url, href)
                    
                    # 检查域名是否被阻止
                    if self._is_domain_blocked(absolute_url):
                        self.logger.debug(f"域名已被阻止，跳过URL: {absolute_url}")
                        continue
                    
                    # 应用URL模式过滤
                    if not self._should_include_url(absolute_url):
                        continue
                    
                    # 提取链接文本
                    text = link.text.strip()
                    if not text:
                        # 如果没有直接文本，尝试获取子元素的文本
                        child_elements = link.find_elements(By.XPATH, './/*')
                        text_parts = []
                        for child in child_elements:
                            child_text = child.text.strip()
                            if child_text:
                                text_parts.append(child_text)
                        text = ' '.join(text_parts).strip()
                    
                    # 检查文本长度，如果小于5个字符或超过100个字符则跳过处理
                    # 对于学术论文标题，允许更长的长度
                    if text and (len(text) < 5 or len(text) > 100):
                        if len(text) < 5:
                            self.logger.debug(f"链接文本过短({len(text)}字符)，跳过处理: {text}")
                        else:
                            self.logger.debug(f"链接文本过长({len(text)}字符)，跳过处理: {text[:50]}...")
                        continue
                    
                    links.append({
                        'url': absolute_url,
                        'text': text if text else ''
                    })
                    
                except Exception as e:
                    self.logger.warning(f"处理JavaScript链接时出错: {e}")
                    continue
            
        except Exception as e:
            self.logger.error(f"JavaScript渲染时出错: {e}")
        finally:
            # 关闭WebDriver
            if self.driver:
                self.driver.quit()
                self.driver = None
        
        return links
    
    def _setup_driver(self):
        """设置Chrome WebDriver"""
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
            
            # 自动下载和管理ChromeDriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.set_page_load_timeout(30)
            
            self.logger.info("Chrome WebDriver 初始化成功")
        except Exception as e:
            self.logger.error(f"WebDriver 初始化失败: {e}")
            raise
    
    def _scroll_page(self):
        """滚动页面以触发懒加载"""
        try:
            # 获取页面高度
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            while True:
                # 滚动到页面底部
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                
                # 等待新内容加载
                time.sleep(1)
                
                # 计算新的页面高度
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                
                # 如果页面高度没有变化，说明没有更多内容
                if new_height == last_height:
                    break
                    
                last_height = new_height
                
        except Exception as e:
            self.logger.warning(f"滚动页面时出错: {e}")
    
    def _merge_links(self, static_links, js_links):
        """合并静态和JavaScript提取的链接，去重"""
        all_links = []
        seen_urls = set()
        
        # 先添加静态链接
        for link in static_links:
            if link['url'] not in seen_urls:
                all_links.append(link)
                seen_urls.add(link['url'])
        
        # 再添加JavaScript链接（去重）
        for link in js_links:
            if link['url'] not in seen_urls:
                all_links.append(link)
                seen_urls.add(link['url'])
        
        return all_links
    
    def parse_title(self, response):
        """
        解析页面title，用于填充空的链接文本
        如果无法获取到有效标题，则跳过该URL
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
            # 检查是否是验证码页面或反爬虫页面
            if self._is_anti_bot_page(response):
                self.logger.warning(f"检测到反爬虫页面，跳过URL: {response.url}")
                raise Item(f"反爬虫页面，跳过: {response.url}")
            
            # 尝试从head中获取title
            title = response.css('head title::text').get()
            
            if title:
                title = title.strip()
                if title and len(title) >= 5:  # 确保title至少5个字符
                    # 检查标题长度，对于学术论文标题允许更长的长度
                    if len(title) > 100:
                        self.logger.debug(f"标题过长({len(title)}字符)，跳过处理: {title[:50]}...")
                        raise DropItem(f"标题过长，跳过: {response.url}")
                    
                    item['text'] = title
                    self.logger.debug(f"获取到title: {title[:50]}...")
                    yield item
                    return
                else:
                    # 如果title为空或太短，尝试从h1标签获取
                    h1_text = response.css('h1::text').get()
                    if h1_text and len(h1_text.strip()) >= 5:
                        h1_text = h1_text.strip()
                        # 检查h1文本长度，对于学术论文标题允许更长的长度
                        if len(h1_text) > 100:
                            self.logger.debug(f"H1文本过长({len(h1_text)}字符)，跳过处理: {h1_text[:50]}...")
                            raise DropItem(f"H1文本过长，跳过: {response.url}")
                        
                        item['text'] = h1_text
                        self.logger.debug(f"使用h1作为title: {h1_text[:50]}...")
                        yield item
                        return
            else:
                # 如果没有title，尝试其他方式获取文本
                h1_text = response.css('h1::text').get()
                if h1_text and len(h1_text.strip()) >= 5:
                    h1_text = h1_text.strip()
                    # 检查h1文本长度，对于学术论文标题允许更长的长度
                    if len(h1_text) > 100:
                        self.logger.debug(f"H1文本过长({len(h1_text)}字符)，跳过处理: {h1_text[:50]}...")
                        raise DropItem(f"H1文本过长，跳过: {response.url}")
                    
                    item['text'] = h1_text
                    self.logger.debug(f"使用h1作为title: {h1_text[:50]}...")
                    yield item
                    return
            
            # 如果所有方法都无法获取到有效标题，跳过该URL
            self.logger.warning(f"无法获取有效标题，跳过URL: {response.url}")
            raise DropItem(f"无法获取有效标题，跳过: {response.url}")
                    
        except DropItem:
            # 重新抛出DropItem异常
            raise
        except Exception as e:
            self.logger.warning(f"获取title时出错，跳过URL: {response.url}, 错误: {e}")
            raise DropItem(f"获取title时出错，跳过: {response.url}")
    
    def _is_anti_bot_page(self, response):
        """检测是否是反爬虫页面"""
        try:
            # 检查页面内容是否包含验证码相关关键词
            content = response.text.lower()
            anti_bot_keywords = [
                'captcha', 'verify', 'verification', 'security check',
                '验证码', '验证', '安全验证', '人机验证'
            ]
            
            for keyword in anti_bot_keywords:
                if keyword in content:
                    return True
            
            # 检查页面是否太短（可能是重定向或验证页面）
            if len(response.text) < 3000:
                return True
                
            return False
        except:
            return False
    
    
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
    
    def closed(self, reason):
        """爬虫关闭时清理资源"""
        if self.driver:
            self.driver.quit()
            self.logger.info("WebDriver 已关闭")
