# 巴西 Olist 电商用户行为与经营分析

> 一个从原始数据到业务洞察的完整数据分析项目：SQL 取数 → Python 清洗建模 → 用户分群与留存分析 → 可视化报告。
> 数据集：Olist Brazilian E-Commerce Public Dataset（约 10 万订单、9 张表、2016–2018）。

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.x-150458?logo=pandas&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
![Status](https://img.shields.io/badge/status-in%20progress-orange)

---

## 1. 项目背景

Olist 是巴西最大的电商平台服务商。本数据集记录了 2016-09 至 2018-10 期间约 10 万笔订单的完整链路数据：订单、商品、支付、评价、客户、卖家与地理位置。

本项目不只追求"跑通代码"，而是围绕**真实业务问题**完成一次端到端分析，并沉淀可复用的指标体系与分析结论。

## 2. 业务问题

1. **经营大盘**：GMV、订单量、客单价随时间如何变化？增长由哪些因素驱动？
2. **用户价值**：用户结构如何？哪些是高价值客户？如何用 RFM 分群？
3. **留存复购**：按月首购的队列留存率如何？复购率处于什么水平？
4. **品类与卖家**：收入是否高度集中在少数品类/卖家？是否符合帕累托法则？
5. **履约体验**：配送时长与超时率如何影响用户评分？

## 3. 数据集

| 文件 | 粒度 | 关键字段 | 用途 |
|---|---|---|---|
| `olist_orders_dataset.csv` | 订单 | order_id, customer_id, order_status, 各环节时间戳 | 主表、时间分析 |
| `olist_order_items_dataset.csv` | 订单商品行 | order_id, product_id, seller_id, price, freight_value | GMV、品类 |
| `olist_order_payments_dataset.csv` | 支付流水 | order_id, payment_type, payment_value | 实收金额 |
| `olist_order_reviews_dataset.csv` | 评价 | order_id, review_score | 满意度 |
| `olist_customers_dataset.csv` | 客户 | customer_id, customer_unique_id, state | 用户唯一标识 |
| `olist_products_dataset.csv` | 商品 | product_id, product_category_name | 品类 |
| `olist_sellers_dataset.csv` | 卖家 | seller_id | 卖家分析 |
| `olist_geolocation_dataset.csv` | 邮编 | zip_code_prefix, lat, lng | 地域 |
| `product_category_name_translation.csv` | 品类翻译 | 葡语 → 英语 | 可读性 |

**下载方式**：[Kaggle - Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

> 国内访问 Kaggle 不稳定时，可用 Hugging Face 镜像直接下载，无需登录：
> `https://hf-mirror.com/datasets/bulutttt/olist-raw-data/resolve/main/<文件名>`

把 9 个 CSV 放到 `data/raw/` 目录（文件名保持不变）。

> ⚠️ 数据体积较大且受 Kaggle 授权限制，`data/` 已在 `.gitignore` 中排除，不提交到仓库。

## 4. 项目结构

```
olist-ecommerce-analysis/
├── data/
│   ├── raw/                  # 原始 CSV（不提交）
│   └── processed/            # 清洗后的宽表（不提交）
├── sql/                      # DuckDB 可直接运行的 SQL
│   ├── 01_business_overview.sql
│   ├── 02_rfm_segmentation.sql
│   ├── 03_cohort_retention.sql
│   └── 04_category_pareto.sql
├── src/
│   ├── config.py             # 路径与常量
│   ├── load_data.py          # 数据读取与类型声明
│   ├── cleaning.py           # 清洗与宽表构建
│   ├── rfm.py                # RFM 打分与分群
│   ├── visualize.py          # 图表生成
│   └── pipeline.py           # 一键运行入口
├── notebooks/
│   └── 01_exploration.ipynb  # 探索性分析与可视化
├── reports/figures/          # 输出图表
├── requirements.txt
└── README.md
```

## 5. 技术栈

- **数据读取/清洗**：Python + Pandas
- **SQL 分析**：DuckDB（可直接查询 CSV，无需建库；语法与 PostgreSQL / Hive 高度接近）
- **可视化**：Matplotlib + Seaborn
- **环境**：Python 3.13

## 6. 核心指标定义

| 指标 | 定义 |
|---|---|
| GMV | `SUM(order_items.price)`，不含运费 |
| 客单价 AOV | GMV / 有效订单数 |
| 实收金额 | `SUM(order_payments.payment_value)` |
| 复购率 | 下单 ≥ 2 次的用户数 / 总用户数（按 `customer_unique_id`） |
| RFM | R=最近一次购买距今天数；F=购买次数；M=累计消费金额 |
| 留存率 | 首购月为 cohort，后续第 N 月仍下单的用户占比 |
| 超时率 | 实际送达时间 > 预计送达时间的订单占比 |

## 7. 分析流程与任务清单

- [ ] **Step 0 环境准备**：安装依赖、下载数据到 `data/raw/`
- [ ] **Step 1 数据质量检查**：缺失值、重复值、时间字段异常、状态分布
- [ ] **Step 2 订单宽表**：把 orders / items / payments / reviews / customers 聚合成订单级宽表
- [ ] **Step 3 经营大盘**：月度 GMV、订单量、AOV、取消率
- [ ] **Step 4 用户分群**：RFM 打分 → 8 类客户 → 各群规模与价值
- [ ] **Step 5 留存分析**：cohort 留存矩阵、复购率
- [ ] **Step 6 品类/卖家**：帕累托分析、头部品类画像
- [ ] **Step 7 履约与满意度**：配送时长分箱 vs 评分
- [ ] **Step 8 输出报告**：图表 + README 结论 + 简历项目描述

## 8. 快速开始

```bash
# 1. 创建虚拟环境
py -3.13 -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate      # macOS / Linux

# 2. 安装依赖
pip install -r requirements.txt

# 3. 准备数据：把 Kaggle 下载的 9 个 CSV 放到 data/raw/

# 4. 一键生成宽表与 RFM 结果
python -m src.pipeline

# 5. 生成图表到 reports/figures/
python -m src.visualize

# 6. 运行 SQL（DuckDB）
duckdb -c ".read sql/01_business_overview.sql"
```

## 9. 主要结论

> 待分析完成后补充。每条结论都建议遵循「现象 → 数据 → 业务解释 → 建议」的结构。

### 图表

**月度 GMV 与客单价**：GMV 从 2017-01 的 12 万雷亚尔增长到 2018-08 的 85 万，客单价稳定在 125–155 之间。

![月度 GMV 与客单价](reports/figures/monthly_gmv.png)

**RFM 客户分层**：人数占比与消费额占比的错配，说明价值高度集中在少数客户群。

![RFM 客户分层](reports/figures/rfm_segments.png)

**品类帕累托**：74 个品类中，前 20 类累计贡献约 85% 收入，长尾很长。

![品类帕累托](reports/figures/category_pareto.png)

## 10. 后续规划

- [ ] 增加 A/B 测试分析与统计显著性检验
- [ ] 用 `customer_unique_id` + 地理位置做地域分析
- [ ] 接入 Tableau / Power BI 做交互式看板
