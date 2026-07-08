"""
所有 UI 中文字符串集中管理。
"""

# 应用标题
APP_TITLE = "🛒 淘宝电商助手"
APP_SUBTITLE = "明星周边 · 热搜关键词发现 · 图片下载 · 去水印 · 标题改写"

# 侧边栏
SIDEBAR_TITLE = "📋 工作流程"
SIDEBAR_SETTINGS = "⚙️ 设置"

# 步骤名称
STEP_NAMES = {
    1: "热搜关键词",
    2: "下载图片",
    3: "去除水印",
    4: "改写标题",
    5: "打包导出",
}
STEP_ICONS = {
    1: "🔍",
    2: "📥",
    3: "🖼️",
    4: "✏️",
    5: "📦",
}

# 导航按钮
BTN_BACK = "← 上一步"
BTN_NEXT = "下一步 →"
BTN_RESET = "🔄 开始新的任务"
BTN_RETRY = "重试"
BTN_SKIP = "跳过此步骤"

# Step 1: 热搜关键词
STEP1_TITLE = "🔍 步骤一：发现热搜关键词"
STEP1_DESC = "自动获取平台热搜词，或输入明星名字生成搜索关键词。"
STEP1_SEARCHING = "正在搜索热门关键词..."
STEP1_INPUT_PLACEHOLDER = "输入明星名字，一行一个（如: 周杰伦）"
STEP1_BTN_FETCH = "🔍 获取热搜关键词"
STEP1_BTN_GENERATE = "✨ 从明星名字生成关键词"
STEP1_SELECTED_COUNT = "已选择: {} 个关键词"
STEP1_TABLE_HEADER = ["选择", "关键词", "热度", "趋势", "分类"]
STEP1_NO_KEYWORDS = "暂无关键词数据，请输入明星名字或点击「获取热搜关键词」。"

# Step 2: 图片下载
STEP2_TITLE = "📥 步骤二：下载商品图片"
STEP2_DESC = "按关键词搜索淘宝商品，下载并选择要使用的图片。"
STEP2_SEARCHING = "正在搜索: {} ..."
STEP2_DOWNLOADING = "正在下载图片..."
STEP2_DOWNLOAD_COUNT = "已下载: {} / {} 张"
STEP2_SELECTED_COUNT = "已选择: {} 张图片"
STEP2_BTN_SELECT_ALL = "全选"
STEP2_BTN_DESELECT_ALL = "取消全选"
STEP2_IMG_LABEL = "¥{}  |  月销{}"
STEP2_NO_PRODUCTS = "未找到商品。请返回上一步尝试其他关键词。"

# Step 3: 去水印
STEP3_TITLE = "🖼️ 步骤三：去除水印"
STEP3_DESC = "自动检测并去除图片水印，可手动调整。"
STEP3_PROCESSING = "正在去除水印: {} / {} 张"
STEP3_BEFORE = "原图"
STEP3_AFTER = "处理后"
STEP3_STATUS_OK = "✅ 水印已去除"
STEP3_STATUS_NOT_FOUND = "⚠️ 未检测到水印"
STEP3_STATUS_FAILED = "❌ 处理失败"
STEP3_STATUS_SKIPPED = "⏭️ 已跳过"
STEP3_BTN_PROCESS = "🎨 开始去除水印"
STEP3_BTN_MANUAL_MARK = "✏️ 手动标记水印区域"
STEP3_BTN_SKIP_IMAGE = "跳过此图片"
STEP3_NO_IMAGES = "没有可处理的图片。请先下载图片。"

# Step 4: 标题改写
STEP4_TITLE = "✏️ 步骤四：改写产品标题"
STEP4_DESC = "使用 AI 改写标题，保留核心关键词，改变表达方式。"
STEP4_ORIGINAL_TITLE = "原标题"
STEP4_REWRITTEN_TITLE = "改写后"
STEP4_KEYWORD_LABEL = "参考热搜词"
STEP4_ENGINE_OLLAMA = "🟢 Ollama AI 改写"
STEP4_ENGINE_FALLBACK = "🟡 备选方案改写"
STEP4_ENGINE_NONE = "⚪ 未检测到改写服务"
STEP4_BTN_REWRITE_ALL = "✨ 全部改写"
STEP4_BTN_REGENERATE = "🔄 换一个改写"
STEP4_BTN_EDIT = "📝 手动编辑"
STEP4_NO_TITLES = "没有可改写的标题。请先下载图片。"

# Step 5: 打包导出
STEP5_TITLE = "📦 步骤五：预览与导出"
STEP5_DESC = "预览最终素材包内容，一键下载 ZIP 文件。"
STEP5_TABLE_HEADER = ["序号", "图片", "标题", "关键词"]
STEP5_COUNT_LABEL = "共 {} 张图片, {} 个改写标题"
STEP5_BTN_DOWNLOAD = "📥 下载打包文件 (ZIP)"
STEP5_DOWNLOAD_READY = "素材包已准备就绪！"
STEP5_UPLOAD_TIP = "💡 下载后请解压 ZIP 文件，按照里面的 checklist.txt 指引上传到淘宝卖家中心。"
STEP5_NO_ITEMS = "没有可打包的素材。请先完成前面的步骤。"

# 状态提示
MSG_INIT_BROWSER = "正在初始化浏览器..."
MSG_CONNECT_TAOBAO = "正在连接淘宝..."
MSG_LOGIN_REQUIRED = "请在浏览器窗口中登录淘宝后继续。"
MSG_CAPTCHA = "检测到验证码，请在浏览器窗口中完成验证。"
MSG_OLLAMA_NOT_READY = "未检测到 Ollama 服务，将使用备选改写方案。"
MSG_IOPAINT_NOT_READY = "水印去除服务未就绪，将跳过此步骤。"
MSG_STEP_COMPLETE = "✅ {} 完成！"
MSG_ERROR_GENERIC = "出错了，请重试或跳过此步骤。"

# 通用按钮
BTN_START = "开始使用"
BTN_SAVE = "保存"
BTN_CANCEL = "取消"
BTN_CLOSE = "关闭"
