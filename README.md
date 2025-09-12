# InfoGrab - Intelligent Web Link Extractor

A powerful and intelligent web scraping tool that automatically extracts links from websites using multiple strategies (static, JavaScript rendering, and smart detection).

## 🚀 Features

- **Smart Detection**: Automatically determines the best scraping method for each website
- **Multiple Modes**: Static parsing, JavaScript rendering, and hybrid approaches
- **Redis Caching**: Prevents duplicate processing with intelligent caching
- **MySQL Storage**: Robust data persistence with comprehensive statistics
- **Anti-Crawler Protection**: Built-in detection and handling of anti-bot measures
- **Configurable**: YAML-based site configuration with flexible settings
- **Export Tools**: Generate beautiful Markdown reports from collected data

## 📁 Project Structure

```
InfoGrab5/
├── config/                    # Configuration management
│   ├── __init__.py
│   ├── settings.py           # Centralized settings
│   ├── database.py           # Database configuration
│   └── redis_config.py       # Redis configuration
├── utils/                     # Utility functions
│   ├── __init__.py
│   ├── url_utils.py          # URL processing utilities
│   ├── text_utils.py         # Text processing utilities
│   └── spider_utils.py       # Spider-specific utilities
├── infograb/                  # Scrapy project
│   ├── __init__.py
│   ├── items.py              # Data models
│   ├── pipelines.py          # Data processing pipelines
│   ├── settings.py           # Scrapy settings
│   └── spiders/              # Spider implementations
│       ├── __init__.py
│       ├── base_spider.py    # Base spider class
│       ├── link_extractor.py # Static link extractor
│       ├── js_link_extractor.py # JavaScript link extractor
│       └── smart_link_extractor.py # Smart link extractor
├── scripts/                   # Utility scripts
│   ├── batch_crawler.py      # Batch crawling tool
│   ├── clear_news_links.py   # Database cleanup tool
│   ├── export_news_to_markdown.py # Export tool
│   └── setup_mysql.py        # Database setup tool
├── InfoLog/                   # Generated reports
│   └── log/                  # Markdown reports by date
├── sites_config.yaml         # Site configuration
├── database_setup.sql        # Database schema
├── requirements.txt          # Python dependencies
├── run_spider.py            # Main execution script
└── README.md                # This file
```

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd InfoGrab5
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up MySQL database**:
   ```bash
   python scripts/setup_mysql.py
   ```

4. **Configure Redis (optional but recommended)**:
   ```bash
   # Install Redis server
   # On macOS: brew install redis
   # On Ubuntu: sudo apt-get install redis-server
   
   # Start Redis server
   redis-server
   ```

## ⚙️ Configuration

### Environment Variables

You can configure the system using environment variables:

```bash
# Database settings
export MYSQL_HOST=localhost
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=your_password
export MYSQL_DATABASE=infograb_db

# Redis settings
export REDIS_HOST=localhost
export REDIS_PORT=6379
export REDIS_DB=0
export REDIS_PASSWORD=your_redis_password

# Scrapy settings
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
  
  - name: "36氪"
    url: "https://www.36kr.com"
    mode: "js"
    pattern: "/p/"

global_settings:
  fetch_titles: true
  headless: true
  wait_time: 3
  output_format: "both"
  output_directory: "./results"
```

## 🚀 Usage

### Basic Usage

```bash
# Smart mode (recommended)
python run_spider.py https://example.com

# Force static mode
python run_spider.py https://example.com --static

# Force JavaScript mode
python run_spider.py https://example.com --js

# JavaScript mode with visible browser
python run_spider.py https://example.com --js --visible

# Custom wait time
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
```

### Database Management

```bash
# View database statistics
python -c "from config import DatabaseConfig; DatabaseConfig().get_stats()"

# Clear all news links
python scripts/clear_news_links.py

# Test Redis connection
python -c "from config import RedisConfig; RedisConfig().test_connection()"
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

## 📊 Data Storage

### MySQL Tables

- **news_links**: Stores extracted links with metadata
- **crawl_tasks**: Tracks crawling sessions and statistics

### Redis Caching

- **URL Cache**: Prevents duplicate processing (7-day TTL)
- **Task Cache**: Stores task information (30-day TTL)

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

## 🐛 Troubleshooting

### Common Issues

1. **ChromeDriver Issues**: The system automatically downloads and manages ChromeDriver
2. **Database Connection**: Ensure MySQL is running and credentials are correct
3. **Redis Connection**: Redis is optional but recommended for performance
4. **Memory Usage**: JavaScript rendering can be memory-intensive

### Debug Mode

```bash
# Enable debug logging
export SCRAPY_LOG_LEVEL=DEBUG
python run_spider.py https://example.com
```

## 📈 Performance

- **Static Mode**: Fastest, suitable for traditional websites
- **JavaScript Mode**: Slower but handles modern SPAs
- **Smart Mode**: Automatically balances speed and effectiveness
- **Caching**: Redis significantly reduces duplicate processing

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with [Scrapy](https://scrapy.org/) web scraping framework
- Uses [Selenium](https://selenium.dev/) for JavaScript rendering
- Powered by [Redis](https://redis.io/) for caching
- Data stored in [MySQL](https://www.mysql.com/) database