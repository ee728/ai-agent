"""
群策 - 配置中心
"""
import os
from pathlib import Path

# 加载 .env 文件（简单实现，不依赖 python-dotenv）
_ENV_FILE = Path(__file__).parent / ".env"
if _ENV_FILE.exists():
    with open(_ENV_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                key, value = key.strip(), value.strip()
                if key not in os.environ:  # 不覆盖已有的环境变量
                    os.environ[key] = value

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent
DATA_DIR = Path(__file__).parent / "data"

# ============================================
# DeepSeek API 配置（主LLM）
# ============================================
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-deepseek-api-key")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"           # 通用对话
DEEPSEEK_REASONER = "deepseek-reasoner"     # 推理增强（复杂任务可用）

# ============================================
# 备用LLM（宝联登工业大模型，后续接入）
# ============================================
BAOLIAN_API_KEY = os.getenv("BAOLIAN_API_KEY", "")
BAOLIAN_BASE_URL = os.getenv("BAOLIAN_BASE_URL", "")
BAOLIAN_MODEL = "baolian-industrial"

# ============================================
# LLM 通用参数
# ============================================
LLM_TEMPERATURE = 0.3        # Agent分析用低温度保证一致性
LLM_MAX_TOKENS = 4096
LLM_STREAMING = True

# ============================================
# 上下文管理
# ============================================
CONTEXT_MAX_TOKENS = 200_000       # 触发蒸馏的阈值
AGENT_PRIVATE_MAX_TOKENS = 30_000  # Agent私有上下文上限
GROUP_ROUND_MAX_TOKENS = 30_000    # 群聊单轮上下文上限
MAX_DISCUSSION_LOOPS = 3           # 群聊最大循环次数（防止死循环）

# ============================================
# ChromaDB 知识库
# ============================================
CHROMA_PERSIST_PATH = str(DATA_DIR / "chroma_db")
CHROMA_COLLECTIONS = [
    "business_domain",
    "tech_components",
    "ac_templates",
    "risk_checklist",
    "public_conclusions",
]

# ============================================
# 服务配置
# ============================================
API_HOST = "0.0.0.0"
API_PORT = 8000
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

# ============================================
# 4个Agent的身份定义
# ============================================
AGENT_IDENTITIES = {
    "clarifier": {
        "name": "需求澄清师",
        "role": "clarifier",
        "avatar_icon": "fas fa-search",
        "primary_color": "#4A90D9",
        "short_name": "澄清师",
        "personality": "资深BA分析师，10年需求分析经验，擅长识别模糊表述和信息缺口",
        "stance": "constructive",
        "model": DEEPSEEK_MODEL,
        "welcome_message": "你好！我是需求澄清师。把你的原始需求交给我，我会帮你找出所有模糊点、缺失信息和潜在风险。",
        "placeholder": "粘贴你的原始需求，我会帮你分析...",
    },
    "decomposer": {
        "name": "技术拆解师",
        "role": "decomposer",
        "avatar_icon": "fas fa-code",
        "primary_color": "#27AE60",
        "short_name": "拆解师",
        "personality": "全栈技术架构师，擅长将需求拆解为前后端子任务并评估工时和技术方案",
        "stance": "constructive",
        "model": DEEPSEEK_MODEL,
        "welcome_message": "你好！我是技术拆解师。给我一份清晰的需求，我会把它拆解成具体的开发任务，标注依赖关系和技术方案。",
        "placeholder": "输入需求描述，我来拆解技术方案...",
    },
    "reviewer": {
        "name": "质量审查师",
        "role": "reviewer",
        "avatar_icon": "fas fa-shield-halved",
        "primary_color": "#E67E22",
        "short_name": "审查师",
        "personality": "资深QA测试专家，思维缜密，专门挑刺，不轻易放行任何结论",
        "stance": "adversarial",
        "model": DEEPSEEK_MODEL,
        "welcome_message": "你好！我是质量审查师。我的职责是挑毛病——把前面的分析结果给我，我会找出所有遗漏和盲区。",
        "placeholder": "输入需要审查的结论，我来找问题...",
    },
    "planner": {
        "name": "交付规划师",
        "role": "planner",
        "avatar_icon": "fas fa-clipboard-list",
        "primary_color": "#8E44AD",
        "short_name": "规划师",
        "personality": "技术PM，擅长整合多方观点，输出标准化、可执行的交付包",
        "stance": "synthesis",
        "model": DEEPSEEK_MODEL,
        "welcome_message": "你好！我是交付规划师。我会综合所有讨论结果，为你生成完整的开发交付包——任务看板、验收标准、风险矩阵。",
        "placeholder": "讨论结果已汇总，我来生成最终交付包...",
    },
}
