"""
Inspiro - Topic Generator
==========================
Analyzes collected inspirations and generates content creation
topic suggestions with scoring and templating.
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict
from collections import Counter

import models
from classifier import CATEGORIES, get_category_info


# ---------------------------------------------------------------------------
# Topic Templates
# ---------------------------------------------------------------------------

TOPIC_TEMPLATES = {
    "科技创新": [
        "深入浅出：{keyword}的技术原理与实际应用",
        "{keyword}在2026年的发展趋势与机遇",
        "从零开始：如何入门{keyword}开发",
        "{keyword}入门避坑指南：新手常犯的5个错误",
        "为什么{keyword}会改变我们的未来？",
        "一文读懂{keyword}：核心概念与实践路径",
    ],
    "商业创业": [
        "如何围绕{keyword}构建可持续的商业模式",
        "{keyword}赛道的市场分析与入局策略",
        "从0到1：用{keyword}解决用户痛点的实践",
        "{keyword}的变现路径探讨：3种可行方案",
        "创业者必修课：{keyword}的增长黑客策略",
        "案例复盘：成功项目如何利用{keyword}实现破局",
    ],
    "生活感悟": [
        "关于{keyword}，我想和你聊聊这些事",
        "从{keyword}看人生：一次深度的自我反思",
        "{keyword}教会我的N件事",
        "为什么我们都需要重新认识{keyword}",
        "写给迷茫时的自己：关于{keyword}的思考",
        "在快节奏时代，如何与{keyword}和解",
    ],
    "学习教育": [
        "高效学习指南：如何快速掌握{keyword}",
        "{keyword}学习路线图：从入门到进阶",
        "费曼学习法实战：用{keyword}检验你的理解",
        "关于{keyword}的读书笔记与心得分享",
        "自学{keyword}的完整方法论",
        "打破认知边界：{keyword}的知识体系梳理",
    ],
    "健康运动": {
        "": []
    },
    "旅行探索": [
        "小众目的地推荐：{keyword}深度游攻略",
        "一个人的{keyword}之旅：所见所思",
        "{keyword}旅行避坑指南：行前必看",
        "从计划到出发：{keyword}自由行全攻略",
        "在路上：{keyword}带给我的改变",
        "用镜头记录{keyword}：旅行摄影技巧分享",
    ],
    "美食烹饪": [
        "厨房小白也能学会的{keyword}做法",
        "探店分享：这座城市最好的{keyword}在哪里",
        "家常{keyword}的3种创意做法",
        "从食材到餐桌：{keyword}的完整烹饪指南",
        "周末在家做{keyword}：简单又治愈",
        "关于{keyword}的一切：挑选、处理与烹饪",
    ],
    "金融理财": [
        "普通人如何通过{keyword}实现财富增长",
        "{keyword}投资入门：风险与收益的平衡",
        "从月光族到理财达人：我的{keyword}实践",
        "{keyword}避坑指南：这些误区你中了几个",
        "深度解析：{keyword}背后的经济学原理",
        "定投{keyword}三年，我学到的教训",
    ],
    "创意设计": [
        "设计灵感：{keyword}的视觉表达",
        "从灵感到作品：{keyword}的创作全过程",
        "{keyword}设计规范与最佳实践",
        "如何用{keyword}提升作品的质感",
        "设计思维：重新思考{keyword}的可能性",
        "配色、排版与构图：{keyword}的设计细节",
    ],
    "职场发展": [
        "职场进阶：如何用{keyword}提升核心竞争力",
        "面试必备：关于{keyword}的高频问题与回答思路",
        "从执行到管理：{keyword}能力的跃迁之路",
        "高效工作法：{keyword}在实际项目中的应用",
        "跳槽季生存指南：{keyword}简历怎么写",
        "职场沟通：如何向领导汇报{keyword}相关的工作",
    ],
}

# Fix the health category (was accidentally a dict)
TOPIC_TEMPLATES["健康运动"] = [
    "科学健身：{keyword}的正确打开方式",
    "从零开始：{keyword}训练计划全指南",
    "上班族如何在忙碌中坚持{keyword}",
    "{keyword}的常见误区，你中招了吗",
    "饮食+运动：用{keyword}重塑健康生活",
    "亲测有效：我的{keyword}逆袭之路",
]

GENERIC_TEMPLATES = [
    "关于{keyword}的深度思考与实践",
    "一文讲透{keyword}：从认知到行动",
    "{keyword}：被忽视的重要话题",
    "为什么现在是关注{keyword}的最佳时机",
    "从多个角度解读{keyword}",
    "写给对{keyword}感兴趣的你",
]


# ---------------------------------------------------------------------------
# Topic Generator
# ---------------------------------------------------------------------------

def generate_topics(min_inspirations: int = 2, max_topics: int = 5) -> List[Dict]:
    """
    Generate content topic suggestions from collected inspirations.

    Args:
        min_inspirations: Minimum inspirations needed per category.
        max_topics: Maximum number of topics to generate.

    Returns:
        List of topic suggestion dicts.
    """
    # Get all active inspirations
    inspirations = models.get_inspirations(status="active", limit=1000)
    if len(inspirations) < min_inspirations:
        return []

    # Group inspirations by category
    by_category = {}
    for insp in inspirations:
        cat = insp["category"]
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(insp)

    # Score categories by inspiration count and recency
    now = datetime.now()
    category_scores = {}
    for cat, insps in by_category.items():
        if len(insps) < min_inspirations:
            continue

        # Base score from count
        score = len(insps) * 1.0

        # Recency bonus (inspirations in last 7 days get extra weight)
        for insp in insps:
            try:
                created = datetime.fromisoformat(insp["created_at"])
                days_ago = (now - created).days
                if days_ago <= 7:
                    score += 0.5
                elif days_ago <= 30:
                    score += 0.2
            except (ValueError, TypeError):
                pass

        # Keyword density bonus
        all_keywords = []
        for insp in insps:
            all_keywords.extend(insp.get("keywords", []))
        keyword_diversity = len(set(all_keywords))
        score += keyword_diversity * 0.1

        category_scores[cat] = score

    if not category_scores:
        return []

    # Sort categories by score
    sorted_cats = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)

    # Generate topics for top categories
    topics = []
    used_templates = set()

    for cat, score in sorted_cats:
        if len(topics) >= max_topics:
            break

        insps = by_category[cat]

        # Extract common keywords across inspirations in this category
        all_keywords = []
        for insp in insps:
            all_keywords.extend(insp.get("keywords", []))
            all_keywords.extend(insp.get("tags", []))

        # Also extract words from content
        for insp in insps:
            words = _extract_content_words(insp["content"])
            all_keywords.extend(words)

        keyword_freq = Counter([k for k in all_keywords if len(k) >= 2])
        top_keywords = [kw for kw, cnt in keyword_freq.most_common(10) if cnt >= 1]

        if not top_keywords:
            continue

        # Pick a random template for this category
        templates = TOPIC_TEMPLATES.get(cat, GENERIC_TEMPLATES)
        available_templates = [
            t for t in templates
            if (cat, t) not in used_templates
        ]
        if not available_templates:
            available_templates = GENERIC_TEMPLATES

        template = random.choice(available_templates)
        used_templates.add((cat, template))

        # Pick a keyword (prefer the most frequent)
        keyword = top_keywords[0] if top_keywords else "这个话题"

        # Generate the topic title
        title = template.format(keyword=keyword)

        # Generate description
        source_ids = [insp["id"] for insp in insps[:5]]
        desc = _generate_description(cat, keyword, insps, top_keywords)

        # Topic score (normalized 0-1)
        topic_score = min(1.0, score / 20.0)

        topics.append({
            "title": title,
            "description": desc,
            "category": cat,
            "source_inspirations": source_ids,
            "score": round(topic_score, 3),
            "supporting_count": len(insps),
        })

    # Sort by score
    topics.sort(key=lambda t: t["score"], reverse=True)
    return topics[:max_topics]


def _extract_content_words(content: str) -> List[str]:
    """Extract meaningful words from content text."""
    import re

    # English words
    english = re.findall(r"[a-zA-Z]{3,}", content)
    english = [w.lower() for w in english]

    # Chinese n-grams (2-4 chars)
    chinese = []
    chinese_text = re.findall(r"[\u4e00-\u9fff]+", content)
    for segment in chinese_text:
        if 2 <= len(segment) <= 4:
            chinese.append(segment)
        elif len(segment) > 4:
            # Extract 2-grams and 3-grams
            for i in range(len(segment) - 1):
                chinese.append(segment[i:i+2])
                if i < len(segment) - 2:
                    chinese.append(segment[i:i+3])

    return english + chinese


def _generate_description(category: str, keyword: str,
                          inspirations: List[Dict],
                          top_keywords: List[str]) -> str:
    """Generate a description for a topic suggestion."""
    count = len(inspirations)
    other_keywords = [k for k in top_keywords if k != keyword][:4]

    desc_parts = []
    desc_parts.append(
        f"基于你收集的 {count} 条「{category}」类灵感自动生成。"
    )
    if other_keywords:
        desc_parts.append(
            f"相关关键词：{', '.join(other_keywords)}。"
        )

    # Add a snippet from the most recent inspiration
    if inspirations:
        latest = inspirations[0]
        snippet = latest["content"][:50]
        if len(latest["content"]) > 50:
            snippet += "..."
        desc_parts.append(f"灵感示例：「{snippet}」")

    return " ".join(desc_parts)


def generate_and_save_topics() -> List[Dict]:
    """Generate topics and save them to the database."""
    min_insp = int(models.get_setting("min_inspirations_for_topic", "2"))
    topics = generate_topics(min_inspirations=min_insp, max_topics=5)

    saved = []
    for topic in topics:
        # Check for duplicate titles
        existing = models.get_topics(limit=100)
        if any(t["title"] == topic["title"] for t in existing):
            continue

        topic_id = models.add_topic(
            title=topic["title"],
            description=topic["description"],
            category=topic["category"],
            source_inspirations=topic["source_inspirations"],
            score=topic["score"],
        )
        topic["id"] = topic_id
        saved.append(topic)

    return saved
