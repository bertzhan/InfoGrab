"""
Text utility functions.
"""

from typing import Optional, List, Set
import re


class TextUtils:
    """Text utility functions."""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean text by removing extra whitespace and special characters."""
        if not text:
            return ''
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Remove common unwanted characters
        text = text.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
        
        return text.strip()
    
    @staticmethod
    def is_valid_title(text: str, min_length: int = 5, max_length: int = 100) -> bool:
        """Check if text is a valid title."""
        if not text:
            return False
        
        clean_text = TextUtils.clean_text(text)
        return min_length <= len(clean_text) <= max_length
    
    @staticmethod
    def extract_text_from_elements(elements: List) -> str:
        """Extract and combine text from multiple elements."""
        text_parts = []
        for element in elements:
            if hasattr(element, 'text'):
                text = element.text.strip()
                if text:
                    text_parts.append(text)
            elif hasattr(element, 'get'):
                text = element.get().strip()
                if text:
                    text_parts.append(text)
            elif isinstance(element, str):
                text = element.strip()
                if text:
                    text_parts.append(text)
        
        return ' '.join(text_parts).strip()
    
    @staticmethod
    def is_anti_bot_content(text: str) -> bool:
        """Check if text contains anti-bot indicators."""
        if not text:
            return False
        
        text_lower = text.lower()
        anti_bot_keywords = [
            'captcha', 'verify', 'verification', 'security check',
            '验证码', '验证', '安全验证', '人机验证',
            'access denied', 'blocked', 'forbidden'
        ]
        
        return any(keyword in text_lower for keyword in anti_bot_keywords)
    
    @staticmethod
    def deduplicate_by_title(news_data: List[tuple]) -> List[tuple]:
        """Remove duplicates based on title similarity."""
        if not news_data:
            return []
        
        seen_titles: Set[str] = set()
        deduplicated_data = []
        duplicate_count = 0
        
        for row in news_data:
            url, text, source, source_url, created_at, updated_at = row
            
            # Clean title text for comparison
            clean_title = TextUtils.clean_text(text).lower() if text else ""
            
            # Skip if title is too short
            if len(clean_title) < 3:
                deduplicated_data.append(row)
                continue
            
            # Check if we've seen this title before
            if clean_title in seen_titles:
                duplicate_count += 1
                continue
            
            # Record this title
            seen_titles.add(clean_title)
            deduplicated_data.append(row)
        
        print(f"📊 去重统计: 原始 {len(news_data)} 条，去重后 {len(deduplicated_data)} 条，跳过 {duplicate_count} 条重复")
        
        return deduplicated_data
    
    @staticmethod
    def format_markdown_content(news_data: List[tuple], hours: int) -> str:
        """Format news data as markdown content."""
        if not news_data:
            return "暂无数据。\n"
        
        # Group by source
        grouped_news = {}
        for row in news_data:
            url, text, source, source_url, created_at, updated_at = row
            if source not in grouped_news:
                grouped_news[source] = []
            grouped_news[source].append({
                'url': url,
                'text': text,
                'source_url': source_url,
                'created_at': created_at,
                'updated_at': updated_at
            })
        
        # Load site configuration for ordering
        from utils.url_utils import URLUtils
        site_config = URLUtils.load_site_config()
        site_order = [site['name'] for site in site_config]
        
        # Generate markdown content
        from datetime import datetime
        today = datetime.now().strftime('%Y-%m-%d')
        markdown_content = f"# {today} 今日关注\n\n"
        
        # Order sources according to configuration
        ordered_sources = []
        
        # First add sites defined in config (in order)
        for site_name in site_order:
            if site_name in grouped_news:
                ordered_sources.append(site_name)
        
        # Then add sites not in config but with data
        for source in grouped_news.keys():
            if source not in ordered_sources:
                ordered_sources.append(source)
        
        for source in ordered_sources:
            news_list = grouped_news[source]
            markdown_content += f"## 📰 {source}\n\n"
            
            # Filter out empty text records and renumber
            valid_news = []
            for news in news_list:
                clean_text = TextUtils.clean_text(news['text'])
                if clean_text:  # Only keep records with valid text
                    valid_news.append(news)
            
            # Number valid records consecutively
            for i, news in enumerate(valid_news, 1):
                clean_text = TextUtils.clean_text(news['text'])
                created_time = news['created_at'].strftime('%Y-%m-%d %H:%M')
                
                markdown_content += f"""### {i}. {clean_text}
> **📅 时间**: {created_time}  **📄 来源**: {source} [Link]({news['url']})

"""
            
            # Add separator between sources
            if len(ordered_sources) > 1:
                markdown_content += "\n\n"
        
        return markdown_content
