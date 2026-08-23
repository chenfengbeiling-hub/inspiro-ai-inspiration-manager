"""
Inspiro - Auto-Classification Engine
=====================================
Automatically classifies inspirations into categories and extracts
keywords using a multilingual (Chinese + English) lexicon-based approach.

No external NLP dependencies - runs purely on keyword matching and
frequency analysis.
"""

import re
from typing import List, Tuple, Dict
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Category Definitions
# ---------------------------------------------------------------------------

CATEGORIES: Dict[str, Dict] = {
    "科技创新": {
        "icon": "🚀",
        "color": "#6366f1",
        "keywords": [
            # Chinese
            "人工智能", "AI", "机器学习", "深度学习", "神经网络", "大模型",
            "编程", "代码", "程序", "软件", "硬件", "算法", "数据", "云计算",
            "区块链", "比特币", "加密", "机器人", "自动化", "芯片", "半导体",
            "互联网", "物联网", "5G", "量子", "开源", "开发者", "极客",
            "技术", "科技", "数码", "智能", "应用", "APP", "小程序",
            "数据库", "服务器", "前端", "后端", "架构",
            # English
            "tech", "technology", "AI", "ML", "machine learning", "code",
            "coding", "programming", "software", "hardware", "algorithm",
            "data", "cloud", "blockchain", "bitcoin", "crypto", "robot",
            "automation", "chip", "semiconductor", "internet", "IoT",
            "quantum", "open source", "developer", "geek", "app",
            "database", "server", "frontend", "backend", "architecture",
            "python", "javascript", "golang", "rust", "api", "saas",
        ],
    },
    "商业创业": {
        "icon": "💼",
        "color": "#f59e0b",
        "keywords": [
            # Chinese
            "创业", "商业", "商业模式", "市场", "营销", "品牌", "产品",
            "用户", "客户", "增长", "流量", "变现", "盈利", "融资",
            "投资", "估值", "股权", "合伙人", "团队", "管理", "战略",
            "竞争", "对手", "赛道", "风口", "机会", "需求", "痛点",
            "运营", "销售", "渠道", "广告", "推广", "私域",
            # English
            "business", "startup", "market", "marketing", "brand",
            "product", "user", "customer", "growth", "traffic",
            "monetize", "profit", "funding", "invest", "valuation",
            "equity", "partner", "team", "management", "strategy",
            "competition", "opportunity", "demand", "pain point",
            "operation", "sales", "channel", "advertising", "promotion",
        ],
    },
    "生活感悟": {
        "icon": "🌱",
        "color": "#10b981",
        "keywords": [
            # Chinese
            "生活", "感悟", "人生", "思考", "反思", "成长", "改变",
            "习惯", "自律", "坚持", "努力", "梦想", "目标", "意义",
            "价值", "幸福", "快乐", "痛苦", "烦恼", "焦虑", "迷茫",
            "选择", "决定", "态度", "心态", "情绪", "关系", "家庭",
            "朋友", "爱情", "孤独", "时间", "岁月", "回忆",
            # English
            "life", "thought", "reflection", "growth", "change",
            "habit", "discipline", "persistence", "dream", "goal",
            "meaning", "value", "happiness", "pain", "worry",
            "anxiety", "choice", "decision", "attitude", "mindset",
            "emotion", "relationship", "family", "friend", "love",
            "loneliness", "time", "memory",
        ],
    },
    "学习教育": {
        "icon": "📚",
        "color": "#3b82f6",
        "keywords": [
            # Chinese
            "学习", "读书", "阅读", "知识", "课程", "教育", "培训",
            "学校", "老师", "学生", "考试", "复习", "笔记", "方法",
            "技巧", "效率", "记忆", "理解", "思考", "思维", "认知",
            "逻辑", "写作", "语言", "英语", "翻译", "单词", "自学",
            "终身学习", "知识体系", "认知升级",
            # English
            "learn", "learning", "study", "read", "reading", "book",
            "knowledge", "course", "education", "training", "school",
            "teacher", "student", "exam", "note", "method", "skill",
            "efficiency", "memory", "understanding", "thinking",
            "cognition", "logic", "writing", "language", "english",
            "self-study", "lifelong learning",
        ],
    },
    "健康运动": {
        "icon": "💪",
        "color": "#ef4444",
        "keywords": [
            # Chinese
            "健康", "运动", "健身", "跑步", "瑜伽", "游泳", "锻炼",
            "身体", "减肥", "增肌", "体能", "睡眠", "作息", "饮食",
            "营养", "维生素", "蛋白质", "卡路里", "体检", "疾病",
            "养生", "心理健康", "压力", "放松", "冥想",
            # English
            "health", "fitness", "exercise", "workout", "running",
            "yoga", "swimming", "body", "weight loss", "muscle",
            "sleep", "diet", "nutrition", "vitamin", "protein",
            "calorie", "medical", "wellness", "mental health",
            "stress", "relax", "meditation", "gym",
        ],
    },
    "旅行探索": {
        "icon": "🌍",
        "color": "#06b6d4",
        "keywords": [
            # Chinese
            "旅行", "旅游", "景点", "出行", "风景", "攻略", "自由行",
            "背包", "民宿", "酒店", "机票", "签证", "护照", "目的地",
            "城市", "小镇", "海边", "山", "徒步", "露营", "自驾",
            "文化", "历史", "博物馆", "美食街", "当地",
            # English
            "travel", "trip", "journey", "tourism", "destination",
            "scenery", "backpack", "hostel", "hotel", "flight",
            "visa", "passport", "city", "town", "beach", "mountain",
            "hiking", "camping", "road trip", "culture", "history",
            "museum", "adventure", "explore",
        ],
    },
    "美食烹饪": {
        "icon": "🍜",
        "color": "#f97316",
        "keywords": [
            # Chinese
            "美食", "烹饪", "做菜", "食谱", "餐厅", "美味", "佳肴",
            "小吃", "甜点", "烘焙", "咖啡", "茶", "饮品", "早餐",
            "午餐", "晚餐", "宵夜", "食材", "调料", "厨艺", "大厨",
            "火锅", "烧烤", "面食", "米饭", "汤",
            # English
            "food", "cooking", "recipe", "restaurant", "delicious",
            "cuisine", "snack", "dessert", "baking", "coffee", "tea",
            "drink", "breakfast", "lunch", "dinner", "ingredient",
            "chef", "hotpot", "BBQ", "noodle", "soup", "taste",
        ],
    },
    "金融理财": {
        "icon": "💰",
        "color": "#eab308",
        "keywords": [
            # Chinese
            "理财", "投资", "股票", "基金", "债券", "储蓄", "存款",
            "利率", "通胀", "通缩", "经济", "金融", "股市", "牛市",
            "熊市", "复利", "分红", "股息", "指数", "定投", "资产",
            "负债", "现金流", "财务自由", "退休", "保险", "税务",
            # English
            "finance", "invest", "investment", "stock", "fund",
            "bond", "saving", "interest rate", "inflation",
            "economy", "financial", "bull market", "bear market",
            "compound interest", "dividend", "index", "asset",
            "liability", "cash flow", "financial freedom",
            "retirement", "insurance", "tax",
        ],
    },
    "创意设计": {
        "icon": "🎨",
        "color": "#ec4899",
        "keywords": [
            # Chinese
            "设计", "创意", "美学", "配色", "排版", "字体", "UI",
            "UX", "视觉", "插画", "摄影", "视频", "剪辑", "音乐",
            "绘画", "艺术", "手工", "DIY", "装修", "家居", "空间",
            "极简", "风格", "灵感", "创作", "作品",
            # English
            "design", "creative", "aesthetic", "color", "typography",
            "font", "UI", "UX", "visual", "illustration", "photo",
            "photography", "video", "editing", "music", "painting",
            "art", "craft", "DIY", "decoration", "interior",
            "minimal", "style", "creation", "artwork",
        ],
    },
    "职场发展": {
        "icon": "🎯",
        "color": "#8b5cf6",
        "keywords": [
            # Chinese
            "职场", "工作", "职业", "跳槽", "面试", "简历", "晋升",
            "加薪", "副业", "自由职业", "远程办公", "同事", "领导",
            "老板", "沟通", "协作", "汇报", "PPT", "会议", "效率",
            "时间管理", "精力管理", "职业规划", "转行",
            # English
            "career", "job", "work", "profession", "interview",
            "resume", "CV", "promotion", "salary", "side hustle",
            "freelance", "remote work", "colleague", "boss",
            "communication", "collaboration", "meeting", "efficiency",
            "time management", "career planning",
        ],
    },
}

# All category names
ALL_CATEGORIES = list(CATEGORIES.keys()) + ["其他"]


# ---------------------------------------------------------------------------
# Text Processing
# ---------------------------------------------------------------------------

def _extract_text_keywords(text: str) -> List[str]:
    """Extract potential keywords from text (both Chinese and English)."""
    keywords = []

    # Extract English words (2+ chars)
    english_words = re.findall(r"[a-zA-Z][a-zA-Z0-9+#.]{1,}", text)
    keywords.extend([w.lower() for w in english_words if len(w) >= 2])

    # Extract Chinese phrases (2-6 chars) using simple n-gram approach
    # for each defined category keyword, check if it appears in text
    for cat_data in CATEGORIES.values():
        for kw in cat_data["keywords"]:
            if re.search(r"[\u4e00-\u9fff]", kw):  # Chinese keyword
                if kw in text:
                    keywords.append(kw)

    return keywords


def _count_keyword_matches(text: str, keywords: List[str]) -> List[str]:
    """Count how many keywords from a list appear in the text."""
    matched = []
    text_lower = text.lower()

    for kw in keywords:
        kw_lower = kw.lower()
        if re.search(r"[\u4e00-\u9fff]", kw_lower):
            # Chinese: substring match
            if kw_lower in text_lower:
                matched.append(kw)
        else:
            # English: word boundary match (case-insensitive)
            if re.search(r"\b" + re.escape(kw_lower) + r"\b", text_lower):
                matched.append(kw)

    return matched


# ---------------------------------------------------------------------------
# Main Classifier
# ---------------------------------------------------------------------------

@dataclass
class ClassificationResult:
    """Result of auto-classification."""
    category: str
    confidence: float
    tags: List[str]
    keywords: List[str]
    all_matches: Dict[str, List[str]]


def classify(text: str) -> ClassificationResult:
    """
    Classify the given text into a category.

    Args:
        text: The inspiration text to classify.

    Returns:
        ClassificationResult with category, confidence, tags, keywords.
    """
    if not text or not text.strip():
        return ClassificationResult(
            category="其他",
            confidence=0.0,
            tags=[],
            keywords=[],
            all_matches={},
        )

    # Count matches for each category
    all_matches: Dict[str, List[str]] = {}
    for cat_name, cat_data in CATEGORIES.items():
        matched = _count_keyword_matches(text, cat_data["keywords"])
        if matched:
            all_matches[cat_name] = matched

    if not all_matches:
        # No matches, try to extract meaningful keywords for tags
        extracted = _extract_text_keywords(text)
        top_keywords = extracted[:5]
        return ClassificationResult(
            category="其他",
            confidence=0.0,
            tags=top_keywords,
            keywords=top_keywords,
            all_matches={},
        )

    # Score categories: number of matches + weight for longer keywords
    category_scores = {}
    for cat_name, matched in all_matches.items():
        # Base score: number of matched keywords
        score = len(matched)
        # Bonus for matching longer/more specific keywords
        score += sum(0.1 * len(kw) for kw in matched if len(kw) > 4)
        # Bonus for matching Chinese keywords (more specific for Chinese text)
        chinese_matches = [kw for kw in matched if re.search(r"[\u4e00-\u9fff]", kw)]
        if chinese_matches:
            score += len(chinese_matches) * 0.5
        category_scores[cat_name] = score

    # Sort by score
    sorted_categories = sorted(
        category_scores.items(), key=lambda x: x[1], reverse=True
    )

    best_category = sorted_categories[0][0]
    best_score = sorted_categories[0][1]
    total_score = sum(s for _, s in sorted_categories)

    # Confidence: how dominant is the best category
    if total_score > 0:
        confidence = min(1.0, best_score / total_score * 1.2)
    else:
        confidence = 0.5

    # Tags: top matched keywords from best category + secondary categories
    tags = list(all_matches[best_category])[:5]
    if len(sorted_categories) > 1:
        second_category = sorted_categories[1][0]
        tags.extend(all_matches[second_category][:2])
    tags = tags[:6]  # Max 6 tags

    # All matched keywords (for topic generation)
    all_keywords = []
    for matched in all_matches.values():
        all_keywords.extend(matched)

    return ClassificationResult(
        category=best_category,
        confidence=round(confidence, 3),
        tags=tags,
        keywords=list(set(all_keywords))[:10],
        all_matches=all_matches,
    )


def get_category_info(category: str) -> Dict:
    """Get icon and color for a category."""
    if category in CATEGORIES:
        return {
            "icon": CATEGORIES[category]["icon"],
            "color": CATEGORIES[category]["color"],
        }
    return {"icon": "📝", "color": "#6b7280"}
