#!/usr/bin/env python3
"""
Redis缓存配置文件
包含Redis连接配置和缓存管理功能
"""

import redis
import os
import hashlib
import json
from datetime import datetime, timedelta


class RedisConfig:
    """Redis配置类"""
    
    def __init__(self):
        # 从环境变量或默认值获取配置
        self.host = os.getenv('REDIS_HOST', 'localhost')
        self.port = int(os.getenv('REDIS_PORT', 6379))
        self.db = int(os.getenv('REDIS_DB', 0))
        self.password = os.getenv('REDIS_PASSWORD', None)
        self.decode_responses = True
        
        # 缓存键前缀
        self.url_cache_prefix = 'infograb:url:'
        self.task_cache_prefix = 'infograb:task:'
        
        # 缓存过期时间（秒）
        self.url_cache_ttl = int(os.getenv('REDIS_URL_TTL', 86400 * 7))  # 7天
        self.task_cache_ttl = int(os.getenv('REDIS_TASK_TTL', 86400 * 30))  # 30天
    
    def get_connection(self):
        """获取Redis连接"""
        try:
            connection = redis.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                password=self.password,
                decode_responses=self.decode_responses,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            return connection
        except Exception as e:
            print(f"Redis连接失败: {e}")
            return None
    
    def test_connection(self):
        """测试Redis连接"""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            # 测试连接
            conn.ping()
            print(f"✅ Redis连接成功: {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"❌ Redis连接失败: {e}")
            return False
    
    def get_url_cache_key(self, url):
        """生成URL缓存键"""
        # 使用URL的MD5哈希作为键的一部分，避免键过长
        url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
        return f"{self.url_cache_prefix}{url_hash}"
    
    def get_task_cache_key(self, task_name):
        """生成任务缓存键"""
        return f"{self.task_cache_prefix}{task_name}"
    
    def is_url_cached(self, url):
        """检查URL是否已缓存"""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            cache_key = self.get_url_cache_key(url)
            return conn.exists(cache_key)
        except Exception as e:
            print(f"检查URL缓存失败: {e}")
            return False
    
    def cache_url(self, url, data=None):
        """缓存URL"""
        try:
            conn = self.get_connection()
            if conn is None:
                return False
            
            cache_key = self.get_url_cache_key(url)
            cache_data = {
                'url': url,
                'cached_at': datetime.now().isoformat()
            }
            
            # 如果有额外数据，将其序列化为JSON字符串
            if data:
                cache_data['data'] = json.dumps(data, ensure_ascii=False)
            
            # 使用Hash结构存储，便于扩展
            conn.hset(cache_key, mapping=cache_data)
            conn.expire(cache_key, self.url_cache_ttl)
            return True
        except Exception as e:
            print(f"缓存URL失败: {e}")
            return False
    
    def get_cached_url_data(self, url):
        """获取缓存的URL数据"""
        try:
            conn = self.get_connection()
            if conn is None:
                return None
            
            cache_key = self.get_url_cache_key(url)
            return conn.hgetall(cache_key)
        except Exception as e:
            print(f"获取缓存URL数据失败: {e}")
            return None
    
    def cache_task_info(self, task_name, task_info):
        """缓存任务信息"""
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
    
    def get_cached_task_info(self, task_name):
        """获取缓存的任务信息"""
        try:
            conn = self.get_connection()
            if conn is None:
                return None
            
            cache_key = self.get_task_cache_key(task_name)
            return conn.hgetall(cache_key)
        except Exception as e:
            print(f"获取缓存任务信息失败: {e}")
            return None
    
    def clear_url_cache(self, pattern=None):
        """清理URL缓存"""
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
    
    def get_cache_stats(self):
        """获取缓存统计信息"""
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


def main():
    """测试Redis配置"""
    print("🔧 测试Redis配置...")
    
    config = RedisConfig()
    
    # 测试连接
    if not config.test_connection():
        print("❌ Redis连接测试失败")
        return False
    
    # 测试缓存功能
    test_url = "https://example.com/test"
    
    print(f"📝 测试URL缓存: {test_url}")
    
    # 检查是否已缓存
    if config.is_url_cached(test_url):
        print("✅ URL已在缓存中")
    else:
        print("📝 URL不在缓存中，进行缓存...")
        config.cache_url(test_url, {"test": "data"})
    
    # 再次检查
    if config.is_url_cached(test_url):
        print("✅ URL缓存成功")
        cached_data = config.get_cached_url_data(test_url)
        print(f"📊 缓存数据: {cached_data}")
    else:
        print("❌ URL缓存失败")
    
    # 获取统计信息
    stats = config.get_cache_stats()
    if stats:
        print(f"📊 缓存统计: {stats}")
    
    print("✅ Redis配置测试完成")
    return True


if __name__ == "__main__":
    main()
