# 股票相关性量化分析

本项目旨在分析顺丰控股与青岛啤酒股票之间的相关性，通过统计学方法量化两只股票的业务关联程度。

## 功能特性

- **数据获取**：自动从公开财经数据源获取历史 K 线数据
- **皮尔逊相关系数**：计算原始收益率相关性（含市场 Beta 噪声）
- **偏相关分析**：扣除沪深300指数影响后的纯粹业务相关性
- **动态滚动相关**：60日滚动窗口的相关性演变分析
- **可视化展示**：价格走势对比与相关性动态演化图表

## 技术栈

- Python 3.x
- NumPy / Pandas - 数据处理
- Matplotlib / Seaborn - 可视化
- Pingouin - 统计分析
- Requests - HTTP 请求

## 安装依赖

```bash
pip install numpy pandas matplotlib seaborn pingouin requests
```

## 使用方法

```bash
python sf_qdpj_correlation.py
```

## 输出示例