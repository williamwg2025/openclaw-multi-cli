# Multi-CLI 多平台爬取技能使用指南
## 技能概述
多平台内容爬取工具，支持主流平台内容搜索、热门获取、数据导出。
## 调用方式
`openclaw multi-cli <平台> <操作> [参数]`
## 可用平台与命令
### 1. 列出所有可用命令
```
openclaw multi-cli list
```
返回所有支持的平台和操作说明。
### 2. 小红书（别名xhs）
#### 操作类型
- `hot`：获取小红书热门内容
- `search`：搜索小红书内容
#### 参数
- `--keyword`：搜索关键词，search操作必填
- `--limit`：返回结果数量，默认10
- `--format`：输出格式，支持json/yaml/md/table，默认json
- `--output`：输出文件路径，可选
#### 示例
```
# 获取热门内容
openclaw multi-cli xiaohongshu hot --limit 10 --format json
# 搜索内容
openclaw multi-cli xhs search --keyword "AI创业" --format md --output ./xhs_result.md
```
#### 返回字段说明
- title：内容标题
- author：作者
- likes：点赞数
- url：内容链接
- keyword：搜索关键词（仅search操作返回）
- platform：平台标识
### 3. B站（别名bili）
#### 操作类型
- `hot`：获取B站热门视频
- `search`：搜索B站视频
#### 参数
- `--keyword`：搜索关键词，search操作必填
- `--limit`：返回结果数量，默认10
- `--format`：输出格式，支持json/yaml/md/table，默认json
- `--output`：输出文件路径，可选
#### 示例
```
# 获取热门视频
openclaw multi-cli bilibili hot --format table
# 搜索视频
openclaw multi-cli bili search --keyword "AI教程" --format yaml
```
#### 返回字段说明
- title：视频标题
- author：UP主
- views：播放量
- bv：视频BV号
- url：视频链接
- keyword：搜索关键词（仅search操作返回）
- platform：平台标识
### 4. 知乎
#### 操作类型
- `hot`：获取知乎热榜
- `search`：搜索知乎内容
#### 参数
- `--keyword`：搜索关键词，search操作必填
- `--limit`：返回结果数量，默认10
- `--format`：输出格式，支持json/yaml/md/table，默认json
- `--output`：输出文件路径，可选
#### 示例
```
# 获取热榜
openclaw multi-cli zhihu hot --format md
# 搜索内容
openclaw multi-cli zhihu search --keyword "大模型" --output ./zhihu_result.json
```
#### 返回字段说明
- title：问题/文章标题
- excerpt：摘要
- hot：热度值
- votes：赞同数
- url：内容链接
- keyword：搜索关键词（仅search操作返回）
- platform：平台标识
## 输出格式说明
- json：结构化JSON格式，适合程序处理
- yaml：易读结构化格式，适合人工阅读
- md：Markdown格式，适合文档输出
- table：表格格式，适合终端展示
## 注意事项
- 复用Chrome已登录会话，需要获取登录态内容请先在Chrome中登录对应平台
- 爬取内容请遵守平台robots协议和相关法律法规
- 返回结果会自动保存到output目录，也可以通过--output指定路径
