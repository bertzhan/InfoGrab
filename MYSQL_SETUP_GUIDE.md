# MySQL数据库集成使用指南

## 概述

InfoGrab现在支持将爬取的新闻数据直接存储到MySQL数据库中，包括以下功能：

- 自动创建数据库表结构
- 存储新闻链接、文本、来源网站和保存时间
- 记录爬取任务信息
- 防重复数据插入
- 支持批量操作

## 数据库表结构

### 1. news_links 表（新闻链接表）
```sql
- url: 新闻链接URL (VARCHAR 2048) - 主键
- text: 链接文本/标题 (TEXT)
- source: 来源网站 (VARCHAR 512)
- source_url: 来源页面URL (VARCHAR 2048)
- created_at: 创建时间 (TIMESTAMP)
- updated_at: 更新时间 (TIMESTAMP)
```

### 2. crawl_tasks 表（爬取任务记录表）
```sql
- id: 主键ID (自增)
- task_name: 任务名称 (VARCHAR 255)
- source_url: 爬取源URL (VARCHAR 2048)
- crawl_mode: 爬取模式 (ENUM: static/js/smart)
- status: 任务状态 (ENUM: running/completed/failed)
- links_count: 提取的链接数量 (INT)
- start_time: 开始时间 (TIMESTAMP)
- end_time: 结束时间 (TIMESTAMP)
- error_message: 错误信息 (TEXT)
```

## 安装和配置

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置MySQL数据库

#### 方法一：环境变量配置（推荐）
```bash
export MYSQL_HOST=localhost
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=your_password
export MYSQL_DATABASE=infograb_db
```

#### 方法二：直接修改settings.py
编辑 `infograb/settings.py` 文件中的数据库配置：
```python
MYSQL_HOST = 'localhost'
MYSQL_PORT = 3306
MYSQL_USER = 'root'
MYSQL_PASSWORD = 'your_password'
MYSQL_DATABASE = 'infograb_db'
```

### 3. 创建数据库和表
```bash
# 运行数据库配置工具
python database_config.py
```

或者手动执行SQL：
```bash
mysql -u root -p < database_setup.sql
```

## 使用方法

### 1. 单次爬取
```bash
python run_spider.py https://example.com
```

### 2. 批量爬取
```bash
python batch_crawler.py sites_config.yaml
```

### 3. 查看数据库统计
```bash
python database_config.py
```

## 数据流程

1. **爬虫启动** → 连接MySQL数据库 → 记录任务开始
2. **数据提取** → 处理每个链接 → 存储到news_links表
3. **防重复** → 使用ON DUPLICATE KEY UPDATE避免重复数据
4. **任务结束** → 更新任务状态 → 关闭数据库连接

## 特性说明

### 1. 防重复机制
- 使用 `(url, source)` 组合作为唯一键
- 重复数据会更新 `text` 和 `source_url` 字段
- 自动更新 `updated_at` 时间戳

### 2. 批量提交
- 每100条记录自动提交一次
- 提高数据库写入性能
- 减少数据库连接开销

### 3. 错误处理
- 数据库连接失败时自动重试
- 单条记录错误不影响其他数据
- 详细的错误日志记录

### 4. 任务跟踪
- 自动记录每个爬取任务
- 包含任务状态、链接数量、执行时间
- 便于监控和调试

## 查询示例

### 查看最新爬取的链接
```sql
SELECT url, text, source, created_at 
FROM news_links 
ORDER BY created_at DESC 
LIMIT 10;
```

### 按来源网站统计
```sql
SELECT source, COUNT(*) as count 
FROM news_links 
GROUP BY source 
ORDER BY count DESC;
```

### 查看爬取任务历史
```sql
SELECT task_name, source_url, status, links_count, start_time, end_time
FROM crawl_tasks 
ORDER BY start_time DESC;
```

### 查找特定网站的链接
```sql
SELECT url, text, created_at 
FROM news_links 
WHERE source = 'example.com' 
ORDER BY created_at DESC;
```

## 故障排除

### 1. 数据库连接失败
- 检查MySQL服务是否运行
- 验证用户名和密码
- 确认数据库是否存在

### 2. 表不存在错误
- 运行 `python database_config.py` 创建表
- 或手动执行 `database_setup.sql`

### 3. 字符编码问题
- 确保数据库使用 `utf8mb4` 字符集
- 检查连接参数中的 `charset` 设置

### 4. 权限问题
- 确保数据库用户有CREATE、INSERT、UPDATE权限
- 检查数据库和表的访问权限

## 性能优化建议

1. **索引优化**：表已包含必要的索引，可根据查询需求添加更多
2. **批量大小**：可调整pipeline中的批量提交大小（默认100条）
3. **连接池**：对于高并发场景，可考虑使用连接池
4. **定期清理**：可定期清理过期的爬取任务记录

## 注意事项

1. 确保MySQL版本 >= 5.7（支持utf8mb4）
2. 建议定期备份数据库
3. 监控数据库磁盘空间使用情况
4. 对于大量数据，考虑分表或分区策略
