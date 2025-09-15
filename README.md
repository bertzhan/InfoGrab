# InfoGrab - Intelligent Web Link Extractor

A powerful and intelligent web scraping tool that automatically extracts links from websites using multiple strategies (static, JavaScript rendering, and smart detection).

## 🚀 Features

- **Smart Detection**: Automatically determines the best scraping method for each website
- **Multiple Modes**: Static parsing, JavaScript rendering, and hybrid approaches
- **Redis Caching**: Prevents duplicate processing with intelligent caching (90%+ hit rate)
- **MySQL Storage**: Robust data persistence with comprehensive statistics
- **Anti-Crawler Protection**: Built-in detection and handling of anti-bot measures
- **Configurable**: YAML-based site configuration with flexible settings
- **Export Tools**: Generate beautiful Markdown reports from collected data
- **Batch Processing**: Process multiple websites efficiently
- **Data Archive**: Automatic organization and archiving of news data

## 📁 Project Structure

```
InfoGrab5/
├── config/                    # 🔧 Centralized configuration
│   ├── settings.py           # Global settings management
│   ├── database.py           # Database configuration
│   └── redis_config.py       # Redis configuration
├── utils/                     # 🛠️ Utility functions
│   ├── url_utils.py          # URL processing
│   ├── text_utils.py         # Text processing
│   └── spider_utils.py       # Spider utilities
├── infograb/                  # 🕷️ Scrapy project
│   ├── spiders/              # Spider implementations
│   ├── pipelines.py          # Data processing
│   └── settings.py           # Scrapy settings
├── scripts/                   # 📜 Utility scripts
│   ├── batch_crawler.py      # Batch processing
│   ├── export_news_to_markdown.py # Export tool
│   ├── clear_news_links.py   # Database cleanup
│   └── setup_mysql.py        # Database setup
├── InfoLog/                   # 📊 Generated reports
│   └── log/                  # Markdown reports by date
├── sites_config.yaml         # Site configuration
├── database_setup.sql        # Database schema
├── requirements.txt          # Python dependencies
└── run_spider.py            # Main execution script
```

## 🛠️ Installation & Setup

### 1. Prerequisites

- Python 3.6+
- MySQL 5.7+ (supports utf8mb4)
- Redis (optional but recommended)

### 2. Install Dependencies

```bash
# Clone repository
git clone <repository-url>
cd InfoGrab

# Install Python dependencies
pip install -r requirements.txt

# Install Chrome binary
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt install -y ./google-chrome-stable_current_amd64.deb
```

### 3. Database Setup

#### Quick Setup
```bash
# Use the automated setup script
python scripts/setup_mysql.py
```

#### Manual Setup
```bash
# Create database and tables
mysql -u root -p < database_setup.sql

# Or use Python configuration
python -c "from config import DatabaseConfig; DatabaseConfig().create_tables()"
```

#### Database Schema

**news_links Table** (News Links Storage):
- `url`: News link URL (VARCHAR 2048) - Primary Key
- `text`: Link text/title (TEXT)
- `source`: Source website (VARCHAR 512)
- `source_url`: Source page URL (VARCHAR 2048)
- `created_at`: Creation timestamp (TIMESTAMP)
- `updated_at`: Update timestamp (TIMESTAMP)

**crawl_tasks Table** (Crawling Task Records):
- `id`: Primary key ID (AUTO_INCREMENT)
- `task_name`: Task name (VARCHAR 255)
- `source_url`: Source URL (VARCHAR 2048)
- `crawl_mode`: Crawling mode (ENUM: static/js/smart)
- `status`: Task status (ENUM: running/completed/failed)
- `links_count`: Number of extracted links (INT)
- `start_time`: Start time (TIMESTAMP)
- `end_time`: End time (TIMESTAMP)
- `error_message`: Error information (TEXT)

### 4. Redis Setup (Optional but Recommended)

#### Install Redis
```bash
# macOS
brew install redis
brew services start redis

# Ubuntu/Debian
sudo apt update
sudo apt install redis-server
sudo systemctl start redis-server
sudo systemctl enable redis-server

# CentOS/RHEL
sudo yum install redis
sudo systemctl start redis
sudo systemctl enable redis
```

#### Test Redis Connection
```bash
python -c "from config import RedisConfig; RedisConfig().test_connection()"
```

## ⚙️ Configuration

### Environment Variables

```bash
# Database Configuration
export MYSQL_HOST=localhost
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=your_password
export MYSQL_DATABASE=infograb_db

# Redis Configuration (Optional)
export REDIS_HOST=localhost
export REDIS_PORT=6379
export REDIS_DB=0
export REDIS_PASSWORD=your_redis_password
export REDIS_URL_TTL=604800  # URL cache 7 days
export REDIS_TASK_TTL=2592000  # Task cache 30 days

# Scrapy Settings
export DOWNLOAD_DELAY=3
export CONCURRENT_REQUESTS=16
```

### Site Configuration

Edit `sites_config.yaml` to configure target websites:

```yaml
sites:
  - name: "新华网"
    url: "https://www.news.cn"
    mode: "js"
    pattern: "/politics/"
    wait_time: 3
  
  - name: "36氪"
    url: "https://www.36kr.com"
    mode: "js"
    pattern: "/p/"

global_settings:
  fetch_titles: true
  headless: true
  wait_time: 3
```

## 🚀 Usage

### Basic Crawling

```bash
# Smart mode (recommended) - automatically chooses best method
python run_spider.py https://example.com

# Force static mode - for traditional websites
python run_spider.py https://example.com --static

# Force JavaScript mode - for modern SPAs
python run_spider.py https://example.com --js

# JavaScript mode with visible browser
python run_spider.py https://example.com --js --visible

# Custom wait time for JavaScript rendering
python run_spider.py https://example.com --js --wait 5
```

### Batch Processing

```bash
# Process all sites in configuration
python scripts/batch_crawler.py sites_config.yaml
```

### Data Export

```bash
# Export last 7 days to Markdown
python scripts/export_news_to_markdown.py 168

# Export last 24 hours
python scripts/export_news_to_markdown.py 24

# Export to custom directory
python scripts/export_news_to_markdown.py 168 -o ./my_exports

# Preview mode (show statistics only)
python scripts/export_news_to_markdown.py 168 --preview

# Disable title deduplication
python scripts/export_news_to_markdown.py 168 --no-dedup
```

### Database Management

```bash
# View database statistics
python -c "from config import DatabaseConfig; DatabaseConfig().get_stats()"

# Test database connection
python -c "from config import DatabaseConfig; DatabaseConfig().test_connection()"

# Clear all news links
python scripts/clear_news_links.py

# Test Redis connection
python -c "from config import RedisConfig; RedisConfig().test_connection()"

# View cache statistics
python -c "from config import RedisConfig; RedisConfig().get_cache_stats()"
```

## 🧠 Smart Detection Algorithm

The smart link extractor uses multiple indicators to determine the best scraping approach:

1. **Link Count**: If static parsing yields fewer than 10 links
2. **JavaScript Frameworks**: Detects React, Vue, Angular, etc.
3. **SPA Features**: Identifies single-page application patterns
4. **Async Loading**: Detects lazy loading and infinite scroll
5. **Modern Web Apps**: Recognizes webpack, ES6 modules, etc.
6. **Content Density**: Analyzes page text content volume

If 2+ indicators are met, JavaScript rendering is automatically used.

## 📊 Data Storage & Caching

### MySQL Storage

- **Duplicate Prevention**: Uses `(url, source)` combination as unique key
- **Batch Processing**: Commits every 50 records automatically
- **Error Handling**: Automatic retry on connection failure
- **Task Tracking**: Records each crawling session with statistics

### Redis Caching

- **URL Cache**: Prevents duplicate processing (7-day TTL)
- **Task Cache**: Stores task information (30-day TTL)
- **Cache Hit Rate**: Typically 90%+ for repeated crawls
- **Performance**: 10-50x faster for repeated crawls
- **Fault Tolerance**: Automatic degradation when Redis unavailable

### Cache Statistics Example
```
📊 Redis缓存统计:
   - 总处理: 226 个URL
   - 缓存命中: 217 个 (96.0%)
   - 新URL: 9 个
   - 跳过重复: 217 个
📈 Redis缓存状态: 237 个URL缓存
```

## 📁 Data Archive System (InfoLog)

### Automatic Organization

Files are automatically organized by date:
```
InfoLog/log/
├── 2025/
│   └── 202509/
│       ├── 2025-09-10 今日关注.md
│       ├── 2025-09-11 今日关注.md
│       └── 2025-09-12 今日关注.md
```

### File Structure

Each daily file contains:
- Header information with export date and statistics
- News grouped by source website
- Individual news items with timestamps and links
- Source statistics and metadata

### Summary Management

```bash
# Update summary statistics
python InfoLog/sync_summary.py

# View summary
cat InfoLog/log/SUMMARY.md
```

## 🔍 Query Examples

### Database Queries

```sql
-- View latest crawled links
SELECT url, text, source, created_at 
FROM news_links 
ORDER BY created_at DESC 
LIMIT 10;

-- Statistics by source website
SELECT source, COUNT(*) as count 
FROM news_links 
GROUP BY source 
ORDER BY count DESC;

-- View crawling task history
SELECT task_name, source_url, status, links_count, start_time, end_time
FROM crawl_tasks 
ORDER BY start_time DESC;

-- Find links from specific website
SELECT url, text, created_at 
FROM news_links 
WHERE source = 'example.com' 
ORDER BY created_at DESC;
```

### Data Analysis

```bash
# Count news by source
grep -r "## 📰" InfoLog/log/ | sort | uniq -c

# Find most active days
find InfoLog/log/ -name "*.md" -exec wc -l {} + | sort -nr

# Search for specific content
grep -r "keyword" InfoLog/log/
```

## 🛠️ Troubleshooting

### Common Issues

#### Database Connection Failed
```bash
# Check MySQL service
sudo systemctl status mysql

# Test connection
python -c "from config import DatabaseConfig; DatabaseConfig().test_connection()"
```

#### Redis Connection Failed
```bash
# Check Redis service
redis-cli ping

# Test connection
python -c "from config import RedisConfig; RedisConfig().test_connection()"
```

#### Import Errors
```bash
# Ensure you're in project root
cd /path/to/InfoGrab5

# Check Python path
python -c "import sys; print(sys.path)"
```

#### ChromeDriver Issues
- The system automatically downloads and manages ChromeDriver
- Ensure Chrome browser is installed
- Check internet connection for driver downloads

### Debug Mode

```bash
# Enable debug logging
export SCRAPY_LOG_LEVEL=DEBUG
python run_spider.py https://example.com
```

### Performance Issues

1. **Memory Usage**: JavaScript rendering can be memory-intensive
2. **Network Timeouts**: Adjust `DOWNLOAD_DELAY` and `CONCURRENT_REQUESTS`
3. **Database Performance**: Monitor connection pool and batch sizes
4. **Redis Performance**: Check memory usage and connection pool

## 📈 Performance Optimization

### Optimization Strategies

1. **Use Redis Caching**: Dramatically improves repeated crawl performance
2. **Batch Processing**: Use batch crawler for multiple sites
3. **Smart Mode**: Let the system choose the best crawling method
4. **Regular Exports**: Keep data organized and accessible

### Performance Characteristics

- **Static Mode**: Fastest, suitable for traditional websites
- **JavaScript Mode**: Slower but handles modern SPAs
- **Smart Mode**: Automatically balances speed and effectiveness
- **Caching**: Redis significantly reduces duplicate processing

### Monitoring

```bash
# Database statistics
python -c "from config import DatabaseConfig; DatabaseConfig().get_stats()"

# Cache statistics
python -c "from config import RedisConfig; RedisConfig().get_cache_stats()"

# System resources
htop  # or top
```

## 🔧 Development

### Adding New Spiders

1. Inherit from `BaseSpider` in `infograb/spiders/base_spider.py`
2. Implement the `parse` method
3. Add any custom logic for your specific use case

### Extending Utilities

- **URL Utils**: Add new URL processing functions
- **Text Utils**: Add new text processing capabilities
- **Spider Utils**: Add new spider-specific utilities

### Configuration

- Modify `config/settings.py` for global settings
- Update `sites_config.yaml` for site-specific configurations
- Use environment variables for deployment-specific settings

### Custom Development

```python
from config import DatabaseConfig, RedisConfig
from utils import URLUtils, TextUtils

# Custom data processing
db_config = DatabaseConfig()
news_data = db_config.get_news_data(hours=24)
processed_data = TextUtils.deduplicate_by_title(news_data)
```

## 🔗 Integration

### With Other Tools

- **Cron Jobs**: Schedule regular crawls and exports
- **Web Servers**: Serve exported Markdown files
- **Analytics**: Process exported data for insights
- **APIs**: Build APIs on top of the data

### Scheduled Tasks

```bash
# Daily export via cron
0 9 * * * cd /path/to/InfoGrab5 && python scripts/export_news_to_markdown.py 24

# Hourly crawling
0 * * * * cd /path/to/InfoGrab5 && python run_spider.py https://news.example.com
```

### Batch Processing Workflow

```bash
# Complete workflow
python scripts/batch_crawler.py sites_config.yaml
python scripts/export_news_to_markdown.py 24
python InfoLog/sync_summary.py
```

## 🎯 Best Practices

### Development

1. **Use Environment Variables**: For deployment configuration
2. **Test Connections**: Before running crawls
3. **Monitor Performance**: Use built-in statistics
4. **Regular Backups**: Database and exported data

### Production

1. **Resource Monitoring**: CPU, memory, disk usage
2. **Error Handling**: Monitor logs for issues
3. **Scheduled Tasks**: Use cron for automation
4. **Data Archiving**: Regular cleanup of old data

### Cache Strategy

1. **Reasonable TTL**: Set cache expiration time based on data update frequency
2. **Monitor Hit Rate**: Keep cache hit rate above 80%
3. **Regular Cleanup**: Periodically clean expired and unused cache data

## 📚 Additional Resources

### External Documentation

- [Scrapy Documentation](https://docs.scrapy.org/)
- [Selenium Documentation](https://selenium-python.readthedocs.io/)
- [Redis Documentation](https://redis.io/documentation)
- [MySQL Documentation](https://dev.mysql.com/doc/)

### Community

- [Scrapy Community](https://scrapy.org/community/)
- [Python Web Scraping](https://realpython.com/beautiful-soup-web-scraper-python/)

## 🤝 Contributing

### Development Setup

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

### Code Style

- Follow PEP 8 guidelines
- Add docstrings to functions
- Include type hints where appropriate
- Write tests for new features

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with [Scrapy](https://scrapy.org/) web scraping framework
- Uses [Selenium](https://selenium.dev/) for JavaScript rendering
- Powered by [Redis](https://redis.io/) for caching
- Data stored in [MySQL](https://www.mysql.com/) database

---

## 📞 Support

If you encounter issues or have questions:

1. Check the troubleshooting section above
2. Review the configuration examples
3. Test database and Redis connections
4. Create an issue in the project repository

Happy crawling! 🕷️
