#!/usr/bin/env python3
"""
OpenClaw Multi-Platform CLI 技能（v1.1.0 优化版）
核心平台：小红书、B站、知乎
功能：内容搜索、热搜获取、内容下载、结构化输出、反爬、缓存、数据清洗
"""
import os
import sys
import json
import argparse
import tempfile
import random
import time
import hashlib
import pickle
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from playwright.sync_api import sync_playwright, Browser, Page, BrowserContext

# 导入适配器
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adapters.base_adapter import BaseAdapter
from adapters.github import GitHubAdapter
from adapters.douyin import DouyinAdapter

SCRIPT_DIR = Path(__file__).parent.resolve()
BASE_DIR = SCRIPT_DIR.parent.resolve()
CONFIG_PATH = BASE_DIR / "config" / "settings.json"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

# 支持的输出格式
SUPPORTED_FORMATS = ["json", "yaml", "md", "table"]

CACHE_DIR = BASE_DIR / "cache"
CACHE_DIR.mkdir(exist_ok=True)

# UA池，用于轮换
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
]

def load_config() -> Dict[str, Any]:
    """加载配置"""
    default_config = {
        "browser_type": "chromium",
        "headless": True,
        "user_data_dir": str(Path.home() / ".config" / "openclaw" / "chrome-data"),
        "default_format": "json",
        "timeout": 30000,
        "enable_cache": True,
        "cache_ttl": 900,  # 缓存有效期，默认15分钟
        "enable_jitter": True,  # 开启请求抖动
        "min_jitter_ms": 1000,  # 最小抖动时间
        "max_jitter_ms": 3000,  # 最大抖动时间
        "enable_ua_rotation": True,  # 开启UA轮换
        "filter_ads": True,  # 过滤广告内容
        "deduplicate": True  # 内容去重
    }
    
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return {**default_config, **json.load(f)}
    return default_config

def get_cache_key(platform: str, action: str, **kwargs) -> str:
    """生成缓存key"""
    key_str = f"{platform}_{action}_{json.dumps(kwargs, sort_keys=True, ensure_ascii=False)}"
    return hashlib.md5(key_str.encode('utf-8')).hexdigest()

def get_cache(cache_key: str, config: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """获取缓存数据"""
    if not config["enable_cache"]:
        return None
    
    cache_file = CACHE_DIR / f"{cache_key}.pkl"
    if not cache_file.exists():
        return None
    
    try:
        with open(cache_file, 'rb') as f:
            cache_data = pickle.load(f)
            if datetime.now() - cache_data["timestamp"] < timedelta(seconds=config["cache_ttl"]):
                return cache_data["data"]
        # 过期缓存自动删除
        cache_file.unlink()
    except Exception:
        pass
    return None

def save_cache(cache_key: str, data: List[Dict[str, Any]], config: Dict[str, Any]):
    """保存缓存数据"""
    if not config["enable_cache"]:
        return
    
    cache_file = CACHE_DIR / f"{cache_key}.pkl"
    try:
        with open(cache_file, 'wb') as f:
            pickle.dump({
                "timestamp": datetime.now(),
                "data": data
            }, f)
    except Exception:
        pass

def request_jitter(config: Dict[str, Any]):
    """请求抖动，模拟人类操作间隔"""
    if not config["enable_jitter"]:
        return
    delay_ms = random.randint(config["min_jitter_ms"], config["max_jitter_ms"])
    time.sleep(delay_ms / 1000)

def clean_data(data: List[Dict[str, Any]], config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """数据清洗：过滤广告、去重"""
    if not data:
        return []
    
    cleaned = []
    seen_urls = set()
    
    for item in data:
        # 过滤空标题内容
        if not item.get("title") or len(item["title"].strip()) < 5:
            continue
            
        # 过滤广告内容
        if config["filter_ads"]:
            title = item["title"].lower()
            ad_keywords = ["广告", "推广", "带货", "限时特惠", "点击购买", "链接", "vx", "微信", "扫码", "福利", "优惠券", "点击链接"]
            if any(k in title for k in ad_keywords):
                continue
                
        # 去重
        if config["deduplicate"]:
            url = item.get("url", "")
            if url and url in seen_urls:
                continue
            seen_urls.add(url)
            
        cleaned.append(item)
    
    return cleaned

class BrowserManager:
    """浏览器管理类，复用会话"""
    _instance = None
    _browser: Optional[Browser] = None
    _context: Optional[BrowserContext] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_context(self, config: Dict[str, Any]) -> BrowserContext:
        """获取浏览器上下文"""
        if not self._context:
            p = sync_playwright().start()
            browser_type = getattr(p, config["browser_type"])
            
            # UA轮换
            extra_args = [
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled"
            ]
            
            if config["enable_ua_rotation"]:
                ua = random.choice(USER_AGENTS)
                extra_args.append(f"--user-agent={ua}")
                
            self._browser = browser_type.launch_persistent_context(
                user_data_dir=config["user_data_dir"],
                headless=config["headless"],
                args=extra_args
            )
            self._context = self._browser
        return self._context
    
    def close(self):
        """关闭浏览器"""
        if self._browser:
            self._browser.close()
            self._browser = None
            self._context = None

class BaseAdapter:
    """平台适配器基类"""
    def __init__(self, page: Page, config: Dict[str, Any]):
        self.page = page
        self.config = config
    
    def hot(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取热搜/热门内容"""
        raise NotImplementedError
    
    def search(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索内容"""
        raise NotImplementedError
    
    def download(self, id: str, output_path: Optional[str] = None, **kwargs) -> str:
        """下载内容"""
        raise NotImplementedError

class XiaohongshuAdapter(BaseAdapter):
    """小红书适配器"""
    def hot(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取小红书热门内容"""
        request_jitter(self.config)
        self.page.goto("https://www.xiaohongshu.com/explore", timeout=self.config["timeout"])
        self.page.wait_for_selector(".note-item", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        notes = self.page.query_selector_all(".note-item")[:limit]
        for note in notes:
            try:
                title = note.query_selector(".title").inner_text().strip() if note.query_selector(".title") else ""
                author = note.query_selector(".author").inner_text().strip() if note.query_selector(".author") else ""
                likes = note.query_selector(".like").inner_text().strip() if note.query_selector(".like") else "0"
                collects = note.query_selector(".collect").inner_text().strip() if note.query_selector(".collect") else "0"
                comments = note.query_selector(".comment").inner_text().strip() if note.query_selector(".comment") else "0"
                shares = note.query_selector(".share").inner_text().strip() if note.query_selector(".share") else "0"
                cover = note.query_selector("img").get_attribute("src") if note.query_selector("img") else ""
                url = note.get_attribute("href") or ""
                if url:
                    url = f"https://www.xiaohongshu.com{url}"
                items.append({
                    "title": title,
                    "author": author,
                    "likes": likes,
                    "collects": collects,
                    "comments": comments,
                    "shares": shares,
                    "cover": cover,
                    "url": url,
                    "platform": "xiaohongshu"
                })
            except Exception as e:
                continue
        return items
    
    def search(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索小红书内容"""
        request_jitter(self.config)
        self.page.goto(f"https://www.xiaohongshu.com/search_result?keyword={keyword}", timeout=self.config["timeout"])
        self.page.wait_for_selector(".note-item", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        notes = self.page.query_selector_all(".note-item")[:limit]
        for note in notes:
            try:
                title = note.query_selector(".title").inner_text().strip() if note.query_selector(".title") else ""
                author = note.query_selector(".author").inner_text().strip() if note.query_selector(".author") else ""
                likes = note.query_selector(".like").inner_text().strip() if note.query_selector(".like") else "0"
                collects = note.query_selector(".collect").inner_text().strip() if note.query_selector(".collect") else "0"
                comments = note.query_selector(".comment").inner_text().strip() if note.query_selector(".comment") else "0"
                shares = note.query_selector(".share").inner_text().strip() if note.query_selector(".share") else "0"
                cover = note.query_selector("img").get_attribute("src") if note.query_selector("img") else ""
                url = note.get_attribute("href") or ""
                if url:
                    url = f"https://www.xiaohongshu.com{url}"
                items.append({
                    "title": title,
                    "author": author,
                    "likes": likes,
                    "collects": collects,
                    "comments": comments,
                    "shares": shares,
                    "cover": cover,
                    "url": url,
                    "keyword": keyword,
                    "platform": "xiaohongshu"
                })
            except Exception as e:
                continue
        return items

class BilibiliAdapter(BaseAdapter):
    """B站适配器"""
    def hot(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取B站热门视频"""
        request_jitter(self.config)
        self.page.goto("https://www.bilibili.com/v/popular/all", timeout=self.config["timeout"])
        self.page.wait_for_selector(".video-card", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        videos = self.page.query_selector_all(".video-card")[:limit]
        for video in videos:
            try:
                title = video.query_selector(".title").inner_text().strip() if video.query_selector(".title") else ""
                author = video.query_selector(".up-name").inner_text().strip() if video.query_selector(".up-name") else ""
                views = video.query_selector(".play").inner_text().strip() if video.query_selector(".play") else "0"
                likes = video.query_selector(".like").inner_text().strip() if video.query_selector(".like") else "0"
                coins = video.query_selector(".coin").inner_text().strip() if video.query_selector(".coin") else "0"
                collects = video.query_selector(".collect").inner_text().strip() if video.query_selector(".collect") else "0"
                danmu = video.query_selector(".danmaku").inner_text().strip() if video.query_selector(".danmaku") else "0"
                cover = video.query_selector("img").get_attribute("src") if video.query_selector("img") else ""
                duration = video.query_selector(".duration").inner_text().strip() if video.query_selector(".duration") else ""
                bv = video.get_attribute("data-bvid") or ""
                url = f"https://www.bilibili.com/video/{bv}" if bv else ""
                items.append({
                    "title": title,
                    "author": author,
                    "views": views,
                    "likes": likes,
                    "coins": coins,
                    "collects": collects,
                    "danmu": danmu,
                    "duration": duration,
                    "cover": cover,
                    "bv": bv,
                    "url": url,
                    "platform": "bilibili"
                })
            except Exception as e:
                continue
        return items
    
    def search(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索B站视频"""
        request_jitter(self.config)
        self.page.goto(f"https://search.bilibili.com/all?keyword={keyword}", timeout=self.config["timeout"])
        self.page.wait_for_selector(".video-item", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        videos = self.page.query_selector_all(".video-item")[:limit]
        for video in videos:
            try:
                title = video.query_selector(".title").inner_text().strip() if video.query_selector(".title") else ""
                author = video.query_selector(".up-name").inner_text().strip() if video.query_selector(".up-name") else ""
                views = video.query_selector(".play").inner_text().strip() if video.query_selector(".play") else "0"
                likes = video.query_selector(".like").inner_text().strip() if video.query_selector(".like") else "0"
                coins = video.query_selector(".coin").inner_text().strip() if video.query_selector(".coin") else "0"
                collects = video.query_selector(".collect").inner_text().strip() if video.query_selector(".collect") else "0"
                danmu = video.query_selector(".danmaku").inner_text().strip() if video.query_selector(".danmaku") else "0"
                duration = video.query_selector(".duration").inner_text().strip() if video.query_selector(".duration") else ""
                cover = video.query_selector("img").get_attribute("src") if video.query_selector("img") else ""
                bv = video.get_attribute("data-bvid") or ""
                url = f"https://www.bilibili.com/video/{bv}" if bv else ""
                items.append({
                    "title": title,
                    "author": author,
                    "views": views,
                    "likes": likes,
                    "coins": coins,
                    "collects": collects,
                    "danmu": danmu,
                    "duration": duration,
                    "cover": cover,
                    "bv": bv,
                    "url": url,
                    "keyword": keyword,
                    "platform": "bilibili"
                })
            except Exception as e:
                continue
        return items

class ZhihuAdapter(BaseAdapter):
    """知乎适配器"""
    def hot(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取知乎热榜"""
        request_jitter(self.config)
        self.page.goto("https://www.zhihu.com/hot", timeout=self.config["timeout"])
        self.page.wait_for_selector(".HotItem", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        questions = self.page.query_selector_all(".HotItem")[:limit]
        for q in questions:
            try:
                title = q.query_selector(".HotItem-title").inner_text().strip() if q.query_selector(".HotItem-title") else ""
                excerpt = q.query_selector(".HotItem-excerpt").inner_text().strip() if q.query_selector(".HotItem-excerpt") else ""
                hot = q.query_selector(".HotItem-metrics").inner_text().strip() if q.query_selector(".HotItem-metrics") else "0"
                answer_count = q.query_selector(".HotItem-answerCount").inner_text().strip() if q.query_selector(".HotItem-answerCount") else "0"
                cover = q.query_selector("img").get_attribute("src") if q.query_selector("img") else ""
                url = q.query_selector(".HotItem-content").get_attribute("href") or ""
                items.append({
                    "title": title,
                    "excerpt": excerpt,
                    "hot": hot,
                    "answer_count": answer_count,
                    "cover": cover,
                    "url": url,
                    "platform": "zhihu"
                })
            except Exception as e:
                continue
        return items
    
    def search(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索知乎内容"""
        request_jitter(self.config)
        self.page.goto(f"https://www.zhihu.com/search?q={keyword}&type=content", timeout=self.config["timeout"])
        self.page.wait_for_selector(".ContentItem", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        contents = self.page.query_selector_all(".ContentItem")[:limit]
        for content in contents:
            try:
                title = content.query_selector(".ContentItem-title").inner_text().strip() if content.query_selector(".ContentItem-title") else ""
                author = content.query_selector(".AuthorInfo-name").inner_text().strip() if content.query_selector(".AuthorInfo-name") else ""
                votes = content.query_selector(".VoteButton--up").inner_text().strip() if content.query_selector(".VoteButton--up") else "0"
                comments = content.query_selector(".ContentItem-commentCount").inner_text().strip() if content.query_selector(".ContentItem-commentCount") else "0"
                collects = content.query_selector(".ContentItem-favCount").inner_text().strip() if content.query_selector(".ContentItem-favCount") else "0"
                excerpt = content.query_selector(".RichContent-inner").inner_text().strip()[:200] + "..." if content.query_selector(".RichContent-inner") else ""
                url = content.query_selector(".ContentItem-title a").get_attribute("href") or ""
                if url:
                    url = f"https://www.zhihu.com{url}"
                items.append({
                    "title": title,
                    "author": author,
                    "votes": votes,
                    "comments": comments,
                    "collects": collects,
                    "excerpt": excerpt,
                    "url": url,
                    "keyword": keyword,
                    "platform": "zhihu"
                })
            except Exception as e:
                continue
        return items

# 平台适配器映射
ADAPTERS = {
    "xiaohongshu": XiaohongshuAdapter,
    "bilibili": BilibiliAdapter,
    "zhihu": ZhihuAdapter,
    "github": GitHubAdapter,
    "douyin": DouyinAdapter
}

def format_output(data: List[Dict[str, Any]], fmt: str, title: str = "") -> str:
    """格式化输出"""
    if not data:
        return "无数据"
    
    if fmt == "json":
        return json.dumps(data, ensure_ascii=False, indent=2)
    
    elif fmt == "yaml":
        import yaml
        return yaml.dump(data, allow_unicode=True, sort_keys=False)
    
    elif fmt == "md":
        output = f"# {title}\n\n"
        for i, item in enumerate(data, 1):
            output += f"## {i}. {item.get('title', '')}\n"
            for k, v in item.items():
                if k != "title":
                    output += f"- **{k}**: {v}\n"
            output += "\n"
        return output
    
    elif fmt == "table":
        if not data:
            return "无数据"
        headers = list(data[0].keys())
        output = "| " + " | ".join(headers) + " |\n"
        output += "| " + " | ".join(["---"] * len(headers)) + " |\n"
        for item in data:
            row = [str(item.get(h, "")) for h in headers]
            output += "| " + " | ".join(row) + " |\n"
        return output
    
    return str(data)

def save_result(data: List[Dict[str, Any]], fmt: str, platform: str, action: str, output_path: Optional[str] = None) -> str:
    """保存结果到文件"""
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = OUTPUT_DIR / f"{platform}_{action}_{timestamp}.{fmt}"
    
    content = format_output(data, fmt, title=f"{platform} {action} 结果")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return str(output_path)

def list_commands() -> str:
    """列出所有可用命令"""
    commands = [
        {
            "platform": "xiaohongshu (xhs)",
            "actions": [
                "hot [--limit N] - 获取热门内容",
                "search --keyword KEYWORD [--limit N] - 搜索内容"
            ]
        },
        {
            "platform": "bilibili (bili)",
            "actions": [
                "hot [--limit N] - 获取热门视频",
                "search --keyword KEYWORD [--limit N] - 搜索视频"
            ]
        },
        {
            "platform": "zhihu",
            "actions": [
                "hot [--limit N] - 获取热榜",
                "search --keyword KEYWORD [--limit N] - 搜索内容"
            ]
        },
        {
            "platform": "github (gh)",
            "actions": [
                "trending [--language LANG] [--limit N] - 获取趋势榜，可指定语言（如python）",
                "search --keyword KEYWORD [--limit N] - 搜索仓库"
            ]
        },
        {
            "platform": "douyin (dy)",
            "actions": [
                "hot [--limit N] - 获取热门视频",
                "search --keyword KEYWORD [--limit N] - 搜索视频",
                "get_video --url URL - 获取单个视频详情，支持短链接"
            ]
        }
    ]
    
    output = "# 可用命令列表\n\n"
    for cmd in commands:
        output += f"## {cmd['platform']}\n"
        for action in cmd['actions']:
            output += f"- {action}\n"
        output += "\n"
    output += "全局参数：\n"
    output += "- --format/-f: 输出格式，支持json/yaml/md/table，默认json\n"
    output += "- --output/-o: 输出文件路径，默认保存到output目录\n"
    output += "- --limit: 返回结果数量，默认10\n"
    output += "- --language: GitHub趋势榜专用，指定编程语言（如python/java/javascript）\n"
    return output

def main():
    parser = argparse.ArgumentParser(description='OpenClaw 多平台CLI工具（MVP版本）')
    parser.add_argument('platform', nargs='?', help='平台名称：xiaohongshu/xhs/bilibili/bili/zhihu/github/gh/douyin/dy，使用list查看所有命令')
    parser.add_argument('action', nargs='?', help='操作：hot/search/trending/download/get_video')
    parser.add_argument('--keyword', type=str, help='搜索关键词')
    parser.add_argument('--language', type=str, help='GitHub趋势榜编程语言，如python/java/javascript')
    parser.add_argument('--id', type=str, help='内容ID（下载用）')
    parser.add_argument('--url', type=str, help='内容URL（抖音视频查询用）')
    parser.add_argument('--limit', type=int, default=10, help='返回结果数量，默认10')
    parser.add_argument('--format', '-f', choices=SUPPORTED_FORMATS, default='json', help='输出格式，默认json')
    parser.add_argument('--output', '-o', type=str, help='输出文件路径')
    parser.add_argument('--headless', action='store_true', help='无头模式运行，默认True')
    parser.add_argument('--no-headless', action='store_true', help='有头模式运行')
    
    args = parser.parse_args()
    
    # 创建目录
    OUTPUT_DIR.mkdir(exist_ok=True)
    LOG_DIR.mkdir(exist_ok=True)
    
    config = load_config()
    if args.no_headless:
        config["headless"] = False
    
    # 列出命令
    if not args.platform or args.platform == "list":
        print(list_commands())
        sys.exit(0)
    
    # 平台别名映射
    platform_alias = {
        "xhs": "xiaohongshu",
        "bili": "bilibili",
        "gh": "github",
        "dy": "douyin"
    }
    platform = platform_alias.get(args.platform, args.platform)
    
    if platform not in ADAPTERS:
        print(f"❌ 不支持的平台：{platform}，支持的平台：{list(ADAPTERS.keys())}")
        sys.exit(1)
    
    if not args.action:
        print("❌ 请指定操作：hot/search")
        sys.exit(1)
    
    try:
        print("🔄 启动浏览器...")
        browser_manager = BrowserManager()
        context = browser_manager.get_context(config)
        page = context.new_page()
        
        print(f"🚀 执行 {platform} {args.action}...")
        
        # 先查缓存
        cache_kwargs = {"limit": args.limit}
        if args.keyword:
            cache_kwargs["keyword"] = args.keyword
        if args.language:
            cache_kwargs["language"] = args.language
        if args.url:
            cache_kwargs["url"] = args.url
            
        cache_key = get_cache_key(platform, args.action, **cache_kwargs)
        cached_data = get_cache(cache_key, config)
        if cached_data:
            print("✅ 命中本地缓存，直接返回结果")
            data = cached_data
        else:
            adapter_class = ADAPTERS[platform]
            adapter = adapter_class(page, config)
            
            data = []
            if args.action == "hot":
                data = adapter.hot(args.limit)
            elif args.action == "trending" and platform == "github":
                data = adapter.trending(args.language, args.limit)
            elif args.action == "search":
                if not args.keyword:
                    print("❌ 搜索需要指定--keyword参数")
                    sys.exit(1)
                data = adapter.search(args.keyword, args.limit)
            elif args.action == "get_video" and platform == "douyin":
                if not args.url:
                    print("❌ 视频查询需要指定--url参数")
                    sys.exit(1)
                video_data = adapter.get_video(args.url)
                data = [video_data] if video_data else []
            else:
                print(f"❌ 不支持的操作：{args.action}")
                sys.exit(1)
                
            # 保存缓存
            save_cache(cache_key, data, config)
            print(f"✅ 数据已缓存，有效期{config['cache_ttl']//60}分钟")
        
        # 数据清洗
        cleaned_data = clean_data(data, config)
        if len(cleaned_data) < len(data):
            print(f"🧹 数据清洗完成：过滤{len(data)-len(cleaned_data)}条低质/广告/重复内容")
        data = cleaned_data
        
        # 输出结果
        print("\n✅ 执行完成！")
        print("="*60)
        print(format_output(data, args.format, title=f"{platform} {args.action} 结果"))
        print("="*60)
        
        # 保存文件
        output_path = save_result(data, args.format, platform, args.action, args.output)
        print(f"📝 结果已保存到：{output_path}")
        
    except Exception as e:
        print(f"❌ 执行失败：{str(e)}")
        sys.exit(1)
    finally:
        browser_manager = BrowserManager()
        browser_manager.close()

if __name__ == '__main__':
    main()
