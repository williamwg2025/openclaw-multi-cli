#!/usr/bin/env python3
"""
GitHub 平台适配器
"""
from typing import List, Dict, Any
from ..base_adapter import BaseAdapter

class GitHubAdapter(BaseAdapter):
    """GitHub适配器"""
    
    def trending(self, language: str = "", limit: int = 10) -> List[Dict[str, Any]]:
        """获取GitHub趋势榜"""
        url = "https://github.com/trending"
        if language:
            url += f"/{language}"
        self.page.goto(url, timeout=self.config["timeout"])
        self.page.wait_for_selector(".Box-row", timeout=self.config["timeout"])
        
        items = []
        repos = self.page.query_selector_all(".Box-row")[:limit]
        for repo in repos:
            try:
                name = repo.query_selector("h2 a").inner_text().strip().replace("\n", "") if repo.query_selector("h2 a") else ""
                description = repo.query_selector("p").inner_text().strip() if repo.query_selector("p") else ""
                stars = repo.query_selector(".Link--muted.d-inline-block.mr-3").inner_text().strip() if repo.query_selector(".Link--muted.d-inline-block.mr-3") else "0"
                forks = repo.query_selector_all(".Link--muted.d-inline-block.mr-3")[1].inner_text().strip() if len(repo.query_selector_all(".Link--muted.d-inline-block.mr-3")) > 1 else "0"
                language = repo.query_selector(".d-inline-block.ml-0 .repo-language-color + span").inner_text().strip() if repo.query_selector(".d-inline-block.ml-0 .repo-language-color + span") else ""
                url = f"https://github.com{repo.query_selector('h2 a').get_attribute('href')}" if repo.query_selector('h2 a') else ""
                items.append({
                    "name": name,
                    "description": description,
                    "stars": stars,
                    "forks": forks,
                    "language": language,
                    "url": url,
                    "platform": "github"
                })
            except Exception as e:
                continue
        return items
    
    def search(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索GitHub仓库"""
        self.page.goto(f"https://github.com/search?q={keyword}&type=repositories", timeout=self.config["timeout"])
        self.page.wait_for_selector(".repo-list-item", timeout=self.config["timeout"])
        
        items = []
        repos = self.page.query_selector_all(".repo-list-item")[:limit]
        for repo in repos:
            try:
                name = repo.query_selector(".repo-list-item h3 a").inner_text().strip() if repo.query_selector(".repo-list-item h3 a") else ""
                description = repo.query_selector(".repo-list-item p").inner_text().strip() if repo.query_selector(".repo-list-item p") else ""
                stars = repo.query_selector(".muted-link .octicon-star + span").inner_text().strip() if repo.query_selector(".muted-link .octicon-star + span") else "0"
                language = repo.query_selector(".repo-language-color + span").inner_text().strip() if repo.query_selector(".repo-language-color + span") else ""
                updated = repo.query_selector("relative-time").inner_text().strip() if repo.query_selector("relative-time") else ""
                url = f"https://github.com{repo.query_selector('.repo-list-item h3 a').get_attribute('href')}" if repo.query_selector('.repo-list-item h3 a') else ""
                items.append({
                    "name": name,
                    "description": description,
                    "stars": stars,
                    "language": language,
                    "updated": updated,
                    "url": url,
                    "keyword": keyword,
                    "platform": "github"
                })
            except Exception as e:
                continue
        return items
