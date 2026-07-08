# 🛒 淘宝电商助手

> 明星周边商家辅助工具 — 热搜关键词发现 → 图片下载 → 去水印 → 标题改写 → 素材打包

**⚠️ 声明**: 本项目为技术练习用途，仅供学习参考。请遵守淘宝平台规则和相关法律法规。

---

## 功能流程

| 步骤 | 功能 | 说明 |
|------|------|------|
| ① 热搜关键词 | 发现热门明星周边搜索词 | 支持淘宝热搜 API + 手动输入明星名字 |
| ② 下载图片 | 下载竞品商品主图 | 按销量排序，可选择下载 |
| ③ 去除水印 | AI 自动去水印 | 基于 LaMa 模型，自动检测右下角水印 |
| ④ 改写标题 | AI 改写商品标题 | Ollama + Qwen2.5（或备选 jieba 分词方案）|
| ⑤ 打包导出 | 一键下载素材 ZIP | 包含图片 + CSV 标题表 + 上传指引 |

---

## 快速开始

### 环境要求

- Python 3.10+
- Chrome 浏览器（已登录淘宝）
- (可选) Ollama + Qwen2.5 模型

### 安装

```bash
# 1. 进入项目目录
cd taobao-assistant

# 2. 运行安装脚本
bash setup.sh

# 3. 激活虚拟环境
source venv/bin/activate

# 4. 启动
streamlit run run.py
```

浏览器会自动打开 http://localhost:8501

### Windows 用户

```cmd
# 1. 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动
streamlit run run.py
```

---

## 可选：安装 Ollama（更好的标题改写效果）

1. 访问 [ollama.com](https://ollama.com) 下载安装
2. 终端运行:
```bash
ollama pull qwen2.5:7b
```
3. 不安装也可以，会自动使用备选改写方案

---

## 配置说明

编辑 `config.yaml` 即可修改运行参数（无需改代码）:

```yaml
crawling:
  max_products_per_keyword: 20   # 每个关键词下载几张图
  min_delay_seconds: 2.0         # 操作最小间隔

watermark:
  mode: "default"                # 水印模式: default | tiled | smart

ollama:
  model: "qwen2.5:7b"           # 使用的 AI 模型
```

---

## 项目结构

```
taobao-assistant/
├── run.py                  # 入口文件
├── config.yaml             # 配置文件
├── src/
│   ├── crawler/            # 淘宝数据采集
│   ├── watermark/          # 水印检测与去除
│   ├── rewriter/           # 标题改写（Ollama + jieba）
│   ├── packager/           # ZIP 素材打包
│   └── ui/                 # Streamlit 界面
│       ├── app.py          # 主入口
│       ├── steps/          # 5 个步骤页面
│       └── components/     # 可复用组件
├── data/                   # 运行时生成的图片和素材
└── setup.sh                # 一键安装脚本
```

---

## 常见问题

**Q: 浏览器一直卡在登录页？**
A: 请确保 Chrome 浏览器已登录淘宝。工具会复用 Chrome 的登录状态。

**Q: 搜索不到商品？**
A: 可能是淘宝反爬机制触发，请稍等几分钟后重试，或减少下载数量。

**Q: 去水印效果不好？**
A: 尝试修改 `config.yaml` 中的 `watermark.mode` 为 `smart` 模式。

**Q: 标题改写效果差？**
A: 建议安装 Ollama 使用 AI 改写方案，比本地分词方案效果好很多。
