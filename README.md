# 把这两个文件传到 GitHub，让境外服务器替你抓外媒

这个文件夹里的东西，就是「GitHub Actions 代抓」的全部素材：

```
.github/workflows/foreign-feeds.yml   定时任务定义（每天北京时间 05:30 跑一次）
scripts/fetch_foreign.py              抓 8 家外媒，写成 feed/latest.json
```

## 上传步骤

1. 注册 GitHub 账号（已有就跳过），登录后右上角 **+ → New repository**
2. 仓库名随意（如 `news-feed`），选 **Public**，勾 **Add a README file**，点 Create
3. 进仓库，点 **Add file → Upload files**，把本文件夹里的 `.github` 和 `scripts` 两个目录**整个拖进去**
   （网页上传支持拖目录，会保留层级；若只拖文件会丢失路径，务必拖目录）
4. 提交（Commit changes）
5. 仓库 **Settings → Actions → General → Workflow permissions**，选 **Read and write**，保存
6. 仓库 **Actions** 标签页 → 左侧 `foreign-feeds` → 右侧 **Run workflow** → 绿色按钮跑一次
7. 等 1–2 分钟刷新，仓库里应出现 `feed/latest.json`，点开能看到条目
8. 复制该文件的 raw 地址：
   `https://raw.githubusercontent.com/你的用户名/news-feed/main/feed/latest.json`

## 让本地读它

打开 `news-bot/config.json`，找到最后那条：

```json
{
  "id": "gh-foreign",
  "name": "境外代抓（GitHub Actions）",
  "type": "remote_json",
  "url": "https://raw.githubusercontent.com/USER/REPO/main/feed/latest.json",
  "enabled": false
}
```

把 `url` 换成第 8 步的地址，`enabled` 改成 `true`，保存。
然后跑一次采集（`python collect.py`），日志里应出现：

```
OK   境外代抓（GitHub Actions）: 48 条，最新 0.1 天前，入选 12
```

## 三个容易踩的坑

- **仓库必须是 Public**：私有仓库的 raw 地址需要带 token，本地方案没做鉴权，会 404。
- **cron 不是准点**：GitHub 免费额度会排队，05:30 那次可能延后十几分钟；采集在 06:30，一般来得及。
- **raw 有缓存**：文件更新后约 5 分钟内，raw 地址仍是旧内容。本地拉了发现没更新，等几分钟再试。

## 它抓什么

| 来源 | 国家 | 性质 |
| --- | --- | --- |
| BBC World | 英国 | 公共广播 |
| The Guardian | 英国 | 商业媒体 |
| New York Times | 美国 | 商业媒体 |
| NPR World | 美国 | 公共广播 |
| Al Jazeera | 卡塔尔 | 商业媒体 |
| Deutsche Welle | 德国 | 公共广播 |
| France 24 | 法国 | 公共广播 |
| Nikkei Asia | 日本 | 商业媒体 |

每源取最新 6 条、只保留 72 小时内的，合并成一个 JSON，通常 30–50 条。

> 注：NPR 和 France 24 其实**直连就能抓**（已接入 config.json，不需要走这一步）。
> 走 GitHub 主要为了 BBC、卫报、NYT、半岛、日经这几家。
