#!/usr/bin/env python3
"""
平台适配器基类
"""
from typing import List, Dict, Any, Optional
from playwright.sync_api import Page

class BaseAdapter:
    """平台适配器基类"""
    
    def __init__(self, page: Page, config: Dict[str, Any]):
        self.page = page
        self.config = config
    
    def hot(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取热门内容"""
        raise NotImplementedError
    
    def search(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索内容"""
        raise NotImplementedError
    
    def download(self, id: str, output_path: Optional[str] = None, **kwargs) -> str:
        """下载内容"""
        raise NotImplementedError
