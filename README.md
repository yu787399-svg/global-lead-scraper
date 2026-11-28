# Global Lead Scraper · 全球企业线索采集器

**中文** | [English](README_en.md)

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white" alt="Playwright">
  <img src="https://img.shields.io/badge/Output-CSV%20%7C%20Excel-217346?logo=microsoftexcel&logoColor=white" alt="CSV">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-6E7681" alt="Platform">
</p>

> 用 Playwright 驱动真实浏览器，按「国家 × 城市 × 行业关键词」批量采集 Google Maps 商家信息（公司名 / 电话 / 邮箱 / 官网 / 地址 / 评分），
> 边抓边存 CSV，支持断点续跑与多进程分片 —— 适合外贸找客户、市场调研、门店/经销商挖掘。

<p align="center">
  <a href="https://yu787399-svg.github.io/tuoke-platform/">
    <img src="https://img.shields.io/badge/🚀_访问拓客平台官网-_WhatsApp_/_TG_/_IG_全自动获客-ff6b35?style=for-the-badge" alt="拓客平台官网">
  </a>
  &nbsp;
  <a href="https://github.com/yu787399-svg/tuoke-platform/releases/latest">
    <img src="https://img.shields.io/badge/⬇️_直接下载-2ea44f?style=for-the-badge" alt="直接下载">
  </a>
</p>

---

## 📊 采集流程

![pipeline](docs/workflow.svg)

---

## 📌 这是什么

一套从 0 到 1 的**全球 B 端线索采集工具集**：

- **输入**：国家 + 城市 + 行业关键词（默认内置电动自行车 / 电动摩托 / 越野摩托词库，可换成任意行业）
- **过程**：自动打开 Google Maps 搜索 → 滚动加载 → 提取商家卡片 → 进入详情页抓取电话 / 邮箱 / 官网
- **输出**：按国家分文件的 CSV / JSON / Excel，可直接导入 CRM 或 WhatsApp / Telegram 群发工具

> ⚠️ 仅用于采集**公开可见的企业信息**。请遵守目标网站服务条款与当地法律，控制请求频率，不要用于骚扰或非法用途。

---

## 🧰 环境准备

| 依赖 | 版本 | 说明 |
| --- | --- | --- |
| Python | 3.9+ | 建议 3.10 / 3.11 |
| Playwright | 最新版 | 浏览器自动化核心 |
| Chromium | 随 Playwright 安装 | 不用装 Chrome |
| 可选 | pandas、openpyxl | 生成 Excel / 合并表 |

```bash
pip install -r requirements.txt
python -m playwright install chromium   # 安装浏览器内核（只需一次）
```

---

## 🚀 快速开始（3 步）

### 1. 改配置

打开最新采集器 `_crawler_v9.py`，修改顶部输出目录：

```python
BASE = r"D:\your\output\dir"   # 改成你自己的输出目录
```

关键词与国家城市在对应配置中维护：

- 关键词：搜索词列表（如 `electric bike shop`、`ebike dealer`）
- 国家/城市：`global_countries.py` 中的 `COUNTRIES` 字典（内置 100+ 国家与主要城市）

### 2. 生成任务队列

```bash
python _build_global_queue.py
```

在输出目录生成 `_global_queue.json`（国家 × 城市 × 关键词 的任务列表）。

### 3. 开始采集

```bash
python _crawler_v9.py
```

多进程分片（4 个终端同时跑，适合大批量）：

```bash
python _crawler_v9.py --slice 0 --total 4
python _crawler_v9.py --slice 1 --total 4
python _crawler_v9.py --slice 2 --total 4
python _crawler_v9.py --slice 3 --total 4
```

每抓到一条立即追加写入对应国家 CSV，中断后重跑会自动跳过已抓记录（增量续跑）。

---

## 🧾 输出示例

`examples/sample_output.csv`（示例数据，非真实客户）：

| country | city | company | phone | email | website | rating |
| --- | --- | --- | --- | --- | --- | --- |
| Germany | Berlin | Sample E-Bike GmbH | +49-30-1234567 | info@example-ebike.de | example-ebike.de | 4.6 |
| France | Lyon | Sample Vélo Électrique SARL | +33-4-12345678 | hello@example-velo.fr | example-velo.fr | 4.7 |
| Brazil | São Paulo | Sample Bikes Ltda | +55-11-1234-5678 | contato@example-bikes.com.br | example-bikes.com.br | 4.5 |
| Russia | Moscow | Sample ElectroMoto LLC | +7-495-123-45-67 | sales@example-moto.ru | example-moto.ru | 4.3 |

完整字段：

| 字段 | 说明 |
| --- | --- |
| country / city | 国家 / 城市 |
| company | 公司 / 门店名称 |
| phone | 电话（部分商家未公开） |
| email | 邮箱（从官网 / 详情页提取，未公开则为空） |
| website | 官网 |
| category | 行业分类 |
| address | 地址 |
| rating / reviews | 评分 / 评价数 |
| image_url | 门店图片 |
| source | 来源（google_maps 等） |
| first_seen | 首次采集时间 |

---

## 📁 脚本地图

| 脚本 | 作用 |
| --- | --- |
| `_build_global_queue.py` | 生成全球任务队列（国家 × 城市 × 关键词） |
| `_crawler_v9.py` | **最新版采集器**：Playwright 多进程、滚动加载、即抓即存、断点续跑 |
| `_crawler_v4.py` ~ `_crawler_v8.py` | 历史迭代版本，可对比学习（v9 功能最全） |
| `global_countries.py` | 全球国家 / 城市 / 语言映射表 |
| `country_collector.py` | 按国家整理输出为统一 CSV（含图片字段） |
| `global_deep_collector.py` | 深度滚动批量提取（每城一个 CSV） |
| `parse_all_gmaps.py` | 解析原始 Maps 文本输出，结构化出公司名 / 地址 |
| `deep_extract.js` / `extract_v2.js` | 页面内执行的 JS 提取逻辑（公司名 / 评分 / 电话 / 官网） |
| `keyword_builder.py` | 按行业批量生成搜索关键词 |
| `check_*.py` / `_check_*.py` | 数据完整性、去重、进度检查小工具 |

> 带 `_` 前缀的多为迭代脚本与调试工具，可按需取用。

---

## ⚙️ 进阶技巧

**换行业**：把关键词换成你的行业（如 `solar panel distributor`、`lithium battery supplier`），国家城市表不用动。

**降频防封**：内置 UA 轮换 + 随机延迟 + webdriver 特征隐藏；大批量建议配合住宅代理（脚本 `USE_PROXY` 处传 `http://user:pass@host:port`），并发控制在 10~30。

**只要电话不要邮箱**：详情页抓取最慢，可在提取函数里跳过点击「网站」按钮，速度约提升 2~3 倍。

**数据清洗**：CSV 去重、按国家合并、生成 Excel 可用 `parse_all_gmaps.py` / `build_*` / `_clean_*` 系列脚本。

---

## ❓ 常见问题

**Q：提示找不到浏览器？**
执行 `python -m playwright install chromium`；国内网络慢可设置 `PLAYWRIGHT_DOWNLOAD_HOST` 镜像。

**Q：跑一会儿就没有新数据？**
Google Maps 对同一 IP 有频率限制。降低并发、加随机延迟，或换代理 IP。

**Q：CSV 用 Excel 打开中文乱码？**
输出统一用 `utf-8-sig`；仍乱码请用「数据 → 从文本导入」并选择 UTF-8。

**Q：能抓其他国家 / 语言吗？**
可以。`global_countries.py` 每个国家带 `lang` 字段，采集时带语言参数即可返回当地语言结果。

---

## 🎁 抓到客户之后，怎么自动开发？

采集只是第一步。把 CSV 里的客户变成订单，需要持续触达 + 及时回复。
我自己在用的配套工具是 **拓客平台**，把「找客户 → 打招呼 → AI 接待 → 跟进」全流程自动化：

<p align="center">
  <a href="https://yu787399-svg.github.io/tuoke-platform/">
    <img src="https://img.shields.io/badge/🎁_注册送_3_天试用-访问官网了解详情-2ea44f?style=for-the-badge" alt="访问拓客平台官网">
  </a>
</p>

- **多平台自动拓客**：WhatsApp / Telegram / Instagram / LinkedIn / Facebook 自动搜索、自动打招呼
- **AI 24 小时自动接待**：凌晨发消息也能即时回复、自动报价、自动发资料
- **客户白名单**：已下单客户一键保护，自动开发信与自动跟进全部跳过，不打扰老客户
- **客户管理 / 批量群发 / 数据导出 / 产品管理**：采集来的线索可直接导入使用
- **运行环境**：Windows 10/11，解压即用，无需安装

> 官方网站：<https://yu787399-svg.github.io/tuoke-platform/>
> 直接下载：<https://github.com/yu787399-svg/tuoke-platform/releases/latest>
> 使用问题 / 定制需求：微信 **787399052**

---

## ⚖️ 免责声明

本项目仅用于技术学习与合法的市场信息收集。使用者需自行确保：

1. 遵守目标平台服务条款与 robots 协议；
2. 遵守所在国家/地区的数据保护法规（如 GDPR）；
3. 不将采集数据用于骚扰、诈骗等违法用途。

因使用不当造成的一切后果由使用者自行承担。

---

<p align="center">
  <sub>如果这个项目对你有帮助，欢迎点个 ⭐ Star。</sub>
</p>
