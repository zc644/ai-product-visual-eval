# AI Product Visual Evaluation Lab

面向电商商品图像生成、编辑结果评测与服装商品检索的 Python 工具原型，包含两套可独立运行的评测流程。

## 1. 商品生成与编辑图像评测

- api_probe.py：根据配置发送 JSON POST 请求，记录 HTTP 状态、响应结构、请求耗时与失败原因。
- image_eval_review.py：导入 JSONL 评分记录，检查分值边界，按模型汇总通过、复核及失败样本，输出 CSV、JSON 与 HTML 审阅页面。
- 默认演示使用 6 条合成评分记录，覆盖低分、超时和越界分值。API 自测通过本地 HTTP 服务验证 200 / 400 响应。

## 2. 服装商品图文检索评测

- fashion_retrieval_eval.py：接收商品及查询的嵌入向量，计算余弦相似度并生成 Top-K 排名。
- 输出逐查询结果、Recall@1、Recall@3 与 MRR。合成样例包含目标排在第二位的查询，并检查零向量等异常输入。

## 快速运行

Python 3.10+，使用标准库，无需安装额外依赖。

```bash
python api_probe.py
python image_eval_review.py
python fashion_retrieval_eval.py
```

默认示例输出位于 evaluation_demo/ 和 fashion_demo/，接口验证结果为 api_probe_result.json。

## 使用真实数据

- `api_probe.py --url <endpoint> --payload <json文件>` 支持将模型接口文档中的 JSON 请求作为输入。鉴权可通过本地环境变量 AI_PROBE_TOKEN 提供。
- `image_eval_review.py --input <JSONL>` 接收 case、model、prompt、scores（语义、感知质量、综合分）或 error 字段。
- `fashion_retrieval_eval.py --input <JSON>` 接收 catalog（sku、vector）和 queries（id、target、vector），可分析真实模型导出的嵌入。

默认演示使用本地模拟 HTTP 和合成样例。尚未验证付费模型接口或加载 FashionCLIP 权重，示例指标仅用于核对计算和报告流程。

## 上游参考

- [VIEScore](https://github.com/TIGER-AI-Lab/VIEScore) — ACL 2024，MIT，上游作者 Max W. F. Ku 等。
- [Marqo-FashionCLIP](https://github.com/marqo-ai/marqo-FashionCLIP) — 服装领域图文嵌入与检索评测，Apache-2.0。

本仓库提供个人 AI Coding 扩展工具，感谢上游研究与开源工作。
