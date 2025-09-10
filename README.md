# InfoGrab - 智能网页链接提取器

这是一个基于Scrapy的智能网页链接提取工具，可以爬取指定网页中的所有href链接和对应的文本内容。**支持智能自动判断页面类型，自动选择最适合的爬取方式**。

## 功能特性

- 提取网页中所有`<a>`标签的href链接
- 获取链接对应的文本内容
- 自动处理相对URL，转换为绝对URL
- 支持多种输出格式（JSON、CSV）
- 可配置的请求延迟和并发设置
- **🧠 智能自动判断模式**：自动检测页面类型并选择最适合的爬取方式
- **支持JavaScript动态加载的页面**（使用Selenium）
- 自动滚动页面触发懒加载
- 智能等待JavaScript执行完成
- **多种爬取模式**：智能模式、静态模式、JavaScript模式
- **🔗 智能链接文本获取**：当链接文本为空时，自动获取目标页面的title
- **📋 批量爬取支持**：通过配置文件批量爬取多个网站

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 方法1：使用便捷脚本（推荐）

#### 🧠 智能自动判断模式（推荐）
```bash
# 自动检测页面类型并选择最适合的爬取方式
python run_spider.py https://example.com
python run_spider.py www.example.com
```

#### 🔧 强制静态HTML页面爬取
```bash
python run_spider.py https://example.com --static
python run_spider.py www.example.com --static
```

#### 🚀 强制JavaScript动态页面爬取
```bash
# 基本JavaScript渲染（无头浏览器）
python run_spider.py https://example.com --js

# 显示浏览器窗口（调试用）
python run_spider.py https://example.com --js --visible

# 自定义等待时间（默认3秒）
python run_spider.py https://example.com --js --wait 5

# 禁用自动获取空链接的title（默认启用）
python run_spider.py https://example.com --no-titles
```

### 方法3：批量爬取（推荐用于多网站）

#### 使用JSON配置文件
```bash
python batch_crawler.py sites_config.yaml
```

#### 使用YAML配置文件
```bash
python batch_crawler.py sites_config.yaml
```

### 方法2：直接使用Scrapy命令

#### 智能自动判断模式
```bash
scrapy crawl smart_link_extractor -a url=https://example.com
```

#### 静态爬取
```bash
scrapy crawl link_extractor -a url=https://example.com
```

#### JavaScript渲染爬取
```bash
scrapy crawl js_link_extractor -a url=https://example.com -a wait_time=3 -a headless=true -a fetch_titles=true
```

## 输出文件

爬取完成后，会在项目根目录生成以下文件：

- `links.json` - JSON格式的链接数据（用于数据交换）
- `links.csv` - CSV格式的链接数据

## 输出数据格式

每个链接包含以下字段：

- `url`: 链接的完整URL（绝对路径）
- `text`: 链接的文本内容
- `source_url`: 来源页面的URL

### 输出数据格式示例

```json
[
  {
    "url": "https://example.com/page1",
    "text": "链接文本",
    "source_url": "https://example.com"
  }
]
```

### CSV格式示例

```csv
url,text,source_url
https://example.com/page1,链接文本,https://example.com
```

## 配置说明

主要配置在 `infograb/settings.py` 中：

- `DOWNLOAD_DELAY`: 请求间隔时间（秒）
- `ROBOTSTXT_OBEY`: 是否遵守robots.txt规则
- `DEFAULT_REQUEST_HEADERS`: 默认请求头
- `AUTOTHROTTLE_ENABLED`: 是否启用自动限速

## 项目结构

```
InfoGrab5/
├── scrapy.cfg                 # Scrapy项目配置文件
├── infograb/                  # 项目包
│   ├── __init__.py
│   ├── items.py              # 数据项定义
│   ├── pipelines.py          # 数据处理管道
│   ├── settings.py           # 项目设置
│   └── spiders/              # 爬虫目录
│       ├── __init__.py
│       ├── link_extractor.py # 静态链接提取爬虫
│       ├── js_link_extractor.py # JavaScript渲染链接提取爬虫
│       └── smart_link_extractor.py # 智能自动判断爬虫
├── run_spider.py             # 便捷运行脚本
├── batch_crawler.py          # 批量爬取脚本
├── sites_config.yaml         # 网站配置文件（YAML格式）
├── test_js.py               # JavaScript功能测试脚本
├── test_smart_mode.py       # 智能判断功能测试脚本
├── test_title_fetch.py      # 智能链接文本获取测试脚本
├── example_usage.py         # 使用示例脚本
├── requirements.txt          # 依赖包列表
└── README.md                # 说明文档
```

## 注意事项

1. 请遵守网站的robots.txt规则
2. 合理设置请求间隔，避免对目标网站造成过大压力
3. 某些网站可能有反爬虫机制，需要调整User-Agent等请求头
4. 确保有网络连接和访问目标网站的权限
5. **JavaScript渲染模式需要Chrome浏览器**，首次运行会自动下载ChromeDriver
6. JavaScript渲染模式比静态爬取慢，但能处理动态加载的内容
7. 如果遇到ChromeDriver问题，请确保Chrome浏览器已安装

## 示例用法

```bash
# 智能自动判断模式（推荐，适用于任何网站）
python run_spider.py https://www.baidu.com
python run_spider.py https://github.com
python run_spider.py https://www.zhihu.com
python run_spider.py https://www.douban.com

# 强制静态爬取（适用于传统HTML页面）
python run_spider.py https://www.baidu.com --static
python run_spider.py https://github.com --static

# 强制JavaScript渲染爬取（适用于SPA、动态加载页面）
python run_spider.py https://www.zhihu.com --js
python run_spider.py https://www.douban.com --js --wait 5

# 调试模式（显示浏览器窗口）
python run_spider.py https://example.com --js --visible

# 批量爬取多个网站
python batch_crawler.py sites_config.yaml
python batch_crawler.py sites_config.yaml
```

爬取完成后，查看生成的 `links.json` 或 `links.csv` 文件即可看到提取的所有链接和文本。

## 智能链接文本获取

### 🔗 功能说明

当爬虫发现链接的文本内容为空时，会自动跳转到目标页面获取页面的title作为链接文本，确保每个链接都有有意义的文本描述。

### 📋 获取优先级

1. **页面title**：从`<head><title>`标签获取
2. **H1标题**：如果title为空，尝试获取`<h1>`标签内容
3. **URL路径**：如果都没有，使用URL的最后部分
4. **完整URL**：最后的fallback方案

### ⚙️ 控制选项

```bash
# 启用智能链接文本获取（默认）
python run_spider.py https://example.com

# 禁用智能链接文本获取
python run_spider.py https://example.com --no-titles
```

### 📊 示例对比

**启用title获取前：**
```json
{
  "url": "https://example.com/page1",
  "text": "",
  "source_url": "https://example.com"
}
```

**启用title获取后：**
```json
{
  "url": "https://example.com/page1", 
  "text": "页面标题 - 示例网站",
  "source_url": "https://example.com"
}
```

## 批量爬取配置

### 📋 配置文件格式

支持YAML格式的配置文件：

#### YAML格式示例 (`sites_config.yaml`)
```json
{
  "sites": [
    {
      "name": "新华网",
      "url": "https://www.news.cn",
      "mode": "smart",
      "description": "新华网首页链接提取"
    },
    {
      "name": "知乎",
      "url": "https://www.zhihu.com",
      "mode": "js",
      "wait_time": 5,
      "description": "知乎首页链接提取（需要JavaScript渲染）"
    }
  ],
  "global_settings": {
    "fetch_titles": true,
    "headless": true,
    "wait_time": 3,
    "output_directory": "./results"
  }
}
```

#### YAML格式示例 (`sites_config.yaml`)
```yaml
sites:
  - name: "新华网"
    url: "https://www.news.cn"
    mode: "smart"
    description: "新华网首页链接提取"
    
  - name: "知乎"
    url: "https://www.zhihu.com"
    mode: "js"
    wait_time: 5
    description: "知乎首页链接提取（需要JavaScript渲染）"

global_settings:
  fetch_titles: true
  headless: true
  wait_time: 3
  output_directory: "./results"
```

### ⚙️ 配置参数说明

#### 网站配置 (`sites`)
- `name`: 网站名称（用于输出目录命名）
- `url`: 网站URL
- `mode`: 爬取模式 (`smart`/`static`/`js`)
- `description`: 网站描述
- `wait_time`: JavaScript等待时间（仅对js模式有效）

#### 全局设置 (`global_settings`)
- `fetch_titles`: 是否获取空链接的title（默认true）
- `headless`: 是否使用无头浏览器（默认true）
- `wait_time`: 默认JavaScript等待时间（默认3秒）
- `output_directory`: 输出目录（默认./results）

### 📁 输出结构

批量爬取会在指定目录下创建带时间戳的文件夹：

```
results/
└── batch_20240909_143022/
    ├── 新华网/
    │   ├── links.json
    │   └── links.csv
    ├── 知乎/
    │   ├── links.json
    │   └── links.csv
    └── batch_summary.txt
```

### 📊 批量爬取报告

每次批量爬取完成后会生成汇总报告：

```
InfoGrab 批量爬取汇总报告
==================================================

执行时间: 2024-09-09 14:30:22
总网站数: 5
成功数: 4
失败数: 1
成功率: 80.0%
总耗时: 45.67秒
平均耗时: 9.13秒/网站

网站列表:
------------------------------
1. 新华网
   URL: https://www.news.cn
   模式: smart
   描述: 新华网首页链接提取

2. 知乎
   URL: https://www.zhihu.com
   模式: js
   描述: 知乎首页链接提取（需要JavaScript渲染）
```

## 智能判断机制

智能爬虫通过以下指标自动判断页面类型：

### 🔍 检测指标

1. **链接数量检测**：如果静态解析获得的链接少于10个，可能需要进行JavaScript渲染
2. **JavaScript框架检测**：检测React、Vue、Angular等现代框架
3. **SPA特征检测**：检测单页应用的特征标识
4. **异步加载检测**：检测懒加载、无限滚动等异步加载模式
5. **现代Web应用特征**：检测Webpack、ES6模块等现代开发特征
6. **页面内容密度**：检测页面文本内容密度

### 📊 判断逻辑

- 满足 **2个或以上指标** 时，自动切换到JavaScript渲染模式
- 否则使用静态爬取模式
- 详细判断过程会在日志中显示

## 三种模式对比

| 特性 | 智能模式 | 静态爬取 | JavaScript渲染 |
|------|----------|----------|----------------|
| 速度 | 智能选择 | 快 | 较慢 |
| 资源消耗 | 智能选择 | 低 | 高 |
| 适用场景 | 任何网站 | 传统HTML页面 | SPA、动态加载页面 |
| 依赖 | 智能选择 | 仅需Scrapy | 需要Chrome浏览器 |
| 用户体验 | 最佳 | 需要手动选择 | 需要手动选择 |
| 示例网站 | 所有网站 | 新闻网站、博客 | 社交媒体、电商网站 |
