#!/usr/bin/env python3
"""
抖音平台适配器
支持：热门获取、关键词搜索、视频详情查询
"""
from typing import List, Dict, Any
import re
from urllib.parse import urlparse
from adapters.base_adapter import BaseAdapter

class DouyinAdapter(BaseAdapter):
    """抖音适配器"""
    
    def _parse_short_url(self, url: str) -> str:
        """解析抖音短链接，获取实际视频ID"""
        try:
            # 先跳转短链接
            response = self.page.request.get(url, max_redirects=5)
            final_url = response.url
            # 提取视频ID
            match = re.search(r'/video/(\d+)', final_url)
            if match:
                return match.group(1)
            match = re.search(r'/share/video/(\d+)', final_url)
            if match:
                return match.group(1)
            return ""
        except Exception:
            return ""
    
    def hot(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取抖音热门视频"""
        request_jitter(self.config)
        self.page.goto("https://www.douyin.com/hot", timeout=self.config["timeout"])
        self.page.wait_for_selector(".video-card", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        videos = self.page.query_selector_all(".video-card")[:limit]
        for video in videos:
            try:
                title = video.query_selector(".title").inner_text().strip() if video.query_selector(".title") else ""
                author = video.query_selector(".author-name").inner_text().strip() if video.query_selector(".author-name") else ""
                likes = video.query_selector(".like-count").inner_text().strip() if video.query_selector(".like-count") else "0"
                comments = video.query_selector(".comment-count").inner_text().strip() if video.query_selector(".comment-count") else "0"
                shares = video.query_selector(".share-count").inner_text().strip() if video.query_selector(".share-count") else "0"
                cover = video.query_selector("img").get_attribute("src") if video.query_selector("img") else ""
                duration = video.query_selector(".duration").inner_text().strip() if video.query_selector(".duration") else ""
                video_id = video.get_attribute("data-video-id") or ""
                url = f"https://www.douyin.com/video/{video_id}" if video_id else ""
                items.append({
                    "title": title,
                    "author": author,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "cover": cover,
                    "duration": duration,
                    "video_id": video_id,
                    "url": url,
                    "platform": "douyin"
                })
            except Exception as e:
                continue
        return items
    
    def search(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索抖音视频"""
        request_jitter(self.config)
        self.page.goto(f"https://www.douyin.com/search/{keyword}/?type=video", timeout=self.config["timeout"])
        self.page.wait_for_selector(".video-card", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        items = []
        videos = self.page.query_selector_all(".video-card")[:limit]
        for video in videos:
            try:
                title = video.query_selector(".title").inner_text().strip() if video.query_selector(".title") else ""
                author = video.query_selector(".author-name").inner_text().strip() if video.query_selector(".author-name") else ""
                likes = video.query_selector(".like-count").inner_text().strip() if video.query_selector(".like-count") else "0"
                comments = video.query_selector(".comment-count").inner_text().strip() if video.query_selector(".comment-count") else "0"
                shares = video.query_selector(".share-count").inner_text().strip() if video.query_selector(".share-count") else "0"
                cover = video.query_selector("img").get_attribute("src") if video.query_selector("img") else ""
                duration = video.query_selector(".duration").inner_text().strip() if video.query_selector(".duration") else ""
                video_id = video.get_attribute("data-video-id") or ""
                url = f"https://www.douyin.com/video/{video_id}" if video_id else ""
                items.append({
                    "title": title,
                    "author": author,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "cover": cover,
                    "duration": duration,
                    "video_id": video_id,
                    "url": url,
                    "keyword": keyword,
                    "platform": "douyin"
                })
            except Exception as e:
                continue
        return items
    
    def get_video(self, url: str) -> Dict[str, Any]:
        """根据抖音链接获取视频详情"""
        video_id = self._parse_short_url(url)
        if not video_id:
            return {}
            
        request_jitter(self.config)
        self.page.goto(f"https://www.douyin.com/video/{video_id}", timeout=self.config["timeout"])
        self.page.wait_for_selector(".video-detail", timeout=self.config["timeout"])
        request_jitter(self.config)
        
        try:
            title = self.page.query_selector(".video-title").inner_text().strip() if self.page.query_selector(".video-title") else ""
            author = self.page.query_selector(".author-info .name").inner_text().strip() if self.page.query_selector(".author-info .name") else ""
            author_fans = self.page.query_selector(".author-info .fans-count").inner_text().strip() if self.page.query_selector(".author-info .fans-count") else ""
            likes = self.page.query_selector(".like-count").inner_text().strip() if self.page.query_selector(".like-count") else "0"
            comments = self.page.query_selector(".comment-count").inner_text().strip() if self.page.query_selector(".comment-count") else "0"
            collects = self.page.query_selector(".collect-count").inner_text().strip() if self.page.query_selector(".collect-count") else "0"
            shares = self.page.query_selector(".share-count").inner_text().strip() if self.page.query_selector(".share-count") else "0"
            desc = self.page.query_selector(".video-desc").inner_text().strip() if self.page.query_selector(".video-desc") else ""
            cover = self.page.query_selector(".video-cover img").get_attribute("src") if self.page.query_selector(".video-cover img") else ""
            duration = self.page.query_selector(".video-duration").inner_text().strip() if self.page.query_selector(".video-duration") else ""
            publish_time = self.page.query_selector(".publish-time").inner_text().strip() if self.page.query_selector(".publish-time") else ""
            
            return {
                "title": title,
                "author": author,
                "author_fans": author_fans,
                "likes": likes,
                "comments": comments,
                "collects": collects,
                "shares": shares,
                "description": desc,
                "cover": cover,
                "duration": duration,
                "publish_time": publish_time,
                "video_id": video_id,
                "url": f"https://www.douyin.com/video/{video_id}",
                "platform": "douyin"
            }
        except Exception as e:
            return {}
