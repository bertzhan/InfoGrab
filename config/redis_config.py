"""
Redis configuration and cache management.
"""

import redis
import hashlib
import json
from typing import Optional, Dict, Any
from datetime import datetime

from .settings import settings


class RedisConfig:
    """Redis configuration and cache management."""
    
    def __init__(self):
        self.config = settings.get_redis_config()
        self.connection: Optional[redis.Redis] = None
        
        # Cache key prefixes
        self.url_cache_prefix = 'infograb:url:'
        self.task_cache_prefix = 'infograb:task:'
        
        # Cache TTL
        self.url_cache_ttl = settings.REDIS_URL_TTL
        self.task_cache_ttl = settings.REDIS_TASK_TTL
    
    def get_connection(self) -> Optional[redis.Redis]:
        """Get Redis connection."""
        try:
            connection = redis.Redis(
                host=self.config['host'],
                port=self.config['port'],
                db=self.config['db'],
                password=self.config['password'],
                decode_responses=self.config['decode_responses'],
                socket_connect_timeout=self.config['socket_connect_timeout'],
                socket_timeout=self.config['socket_timeout'],
                retry_on_timeout=self.config['retry_on_timeout']
            )
            return connection
        except Exception as e:
            print(f"Redis连接失败: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test Redis connection."""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            # Test connection
            conn.ping()
            print(f"✅ Redis连接成功: {self.config['host']}:{self.config['port']}")
            return True
        except Exception as e:
            print(f"❌ Redis连接失败: {e}")
            return False
    
    def get_url_cache_key(self, url: str) -> str:
        """Generate URL cache key."""
        # Use URL's MD5 hash as part of the key to avoid long keys
        url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
        return f"{self.url_cache_prefix}{url_hash}"
    
    def get_task_cache_key(self, task_name: str) -> str:
        """Generate task cache key."""
        return f"{self.task_cache_prefix}{task_name}"
    
    def is_url_cached(self, url: str) -> bool:
        """Check if URL is cached."""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            cache_key = self.get_url_cache_key(url)
            return conn.exists(cache_key)
        except Exception as e:
            print(f"检查URL缓存失败: {e}")
            return False
    
    def cache_url(self, url: str, data: Optional[Dict[str, Any]] = None) -> bool:
        """Cache URL."""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            cache_key = self.get_url_cache_key(url)
            cache_data = {
                'url': url,
                'cached_at': datetime.now().isoformat()
            }
            
            # If there's additional data, serialize it as JSON string
            if data:
                cache_data['data'] = json.dumps(data, ensure_ascii=False)
            
            # Use Hash structure for storage, easy to extend
            conn.hset(cache_key, mapping=cache_data)
            conn.expire(cache_key, self.url_cache_ttl)
            return True
        except Exception as e:
            print(f"缓存URL失败: {e}")
            return False
    
    def get_cached_url_data(self, url: str) -> Optional[Dict[str, str]]:
        """Get cached URL data."""
        try:
            conn = self.get_connection()
            if conn is None:
                return None
            
            cache_key = self.get_url_cache_key(url)
            return conn.hgetall(cache_key)
        except Exception as e:
            print(f"获取缓存URL数据失败: {e}")
            return None
    
    def cache_task_info(self, task_name: str, task_info: Dict[str, Any]) -> bool:
        """Cache task information."""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            cache_key = self.get_task_cache_key(task_name)
            task_info['cached_at'] = datetime.now().isoformat()
            
            conn.hset(cache_key, mapping=task_info)
            conn.expire(cache_key, self.task_cache_ttl)
            return True
        except Exception as e:
            print(f"缓存任务信息失败: {e}")
            return False
    
    def get_cached_task_info(self, task_name: str) -> Optional[Dict[str, str]]:
        """Get cached task information."""
        try:
            conn = self.get_connection()
            if conn is None:
                return None
            
            cache_key = self.get_task_cache_key(task_name)
            return conn.hgetall(cache_key)
        except Exception as e:
            print(f"获取缓存任务信息失败: {e}")
            return None
    
    def clear_url_cache(self, pattern: Optional[str] = None) -> bool:
        """Clear URL cache."""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            if pattern is None:
                pattern = f"{self.url_cache_prefix}*"
            
            keys = conn.keys(pattern)
            if keys:
                conn.delete(*keys)
                print(f"已清理 {len(keys)} 个URL缓存")
            return True
        except Exception as e:
            print(f"清理URL缓存失败: {e}")
            return False
    
    def get_cache_stats(self) -> Optional[Dict[str, Any]]:
        """Get cache statistics."""
        try:
            conn = self.get_connection()
            if conn is None:
                return None
            
            url_keys = conn.keys(f"{self.url_cache_prefix}*")
            task_keys = conn.keys(f"{self.task_cache_prefix}*")
            
            stats = {
                'url_cache_count': len(url_keys),
                'task_cache_count': len(task_keys),
                'total_memory': conn.info('memory')['used_memory_human'],
                'connected_clients': conn.info('clients')['connected_clients']
            }
            
            return stats
        except Exception as e:
            print(f"获取缓存统计失败: {e}")
            return None

