"""
Inspiro - AI Inspiration Manager
=================================
A lightweight web app for capturing inspirations, auto-classifying them,
and generating content creation topic suggestions.

Usage:
    pip install flask
    python app.py

Then open http://localhost:5000 in your browser.
"""

import os
from flask import Flask, render_template, request, jsonify

import models
import classifier
import topic_generator
from scheduler import scheduler

app = Flask(__name__)
app.json.sort_keys = False


def _get_int_arg(name, default, max_value=None):
    """Safely parse an integer query argument."""
    raw = request.args.get(name)
    try:
        value = int(raw) if raw is not None else default
    except (TypeError, ValueError):
        value = default
    if value < 0:
        value = default
    if max_value is not None:
        value = min(value, max_value)
    return value

# Initialize database on startup
models.init_db()


# ---------------------------------------------------------------------------
# Page Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Main page."""
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Inspiration API
# ---------------------------------------------------------------------------

@app.route("/api/inspirations", methods=["GET"])
def get_inspirations():
    """Get inspirations with optional filters.

    Query params:
        category: Filter by category
        status: Filter by status (default: active)
        search: Search in content/title
        limit: Max results (default: 100)
        offset: Skip results (default: 0)
    """
    category = request.args.get("category")
    status = request.args.get("status", "active")
    search = request.args.get("search")
    limit = _get_int_arg("limit", 100, max_value=500)
    offset = _get_int_arg("offset", 0)

    inspirations = models.get_inspirations(
        category=category, status=status, search=search,
        limit=limit, offset=offset,
    )
    total = models.count_inspirations(status=status, category=category)

    return jsonify({
        "inspirations": inspirations,
        "total": total,
    })


@app.route("/api/inspirations", methods=["POST"])
def add_inspiration():
    """Add a new inspiration with auto-classification.

    Request body (JSON):
        {
            "content": "The inspiration text (required)",
            "title": "Optional title"
        }
    """
    data = request.get_json()
    if not data or "content" not in data or not data["content"].strip():
        return jsonify({"error": "Content is required."}), 400

    content = data["content"].strip()
    if len(content) > 5000:
        return jsonify({"error": "Content too long (max 5000 chars)."}), 400

    title = data.get("title", "").strip()

    # Auto-classify
    result = classifier.classify(content)

    # Save to database
    inspiration_id = models.add_inspiration(
        content=content,
        title=title,
        category=result.category,
        tags=result.tags,
        keywords=result.keywords,
        confidence=result.confidence,
    )

    # Get the full record
    insp = models.get_inspiration(inspiration_id)

    return jsonify({
        "message": "灵感已记录",
        "inspiration": insp,
        "classification": {
            "category": result.category,
            "confidence": result.confidence,
            "tags": result.tags,
        },
    }), 201


@app.route("/api/inspirations/<int:inspiration_id>", methods=["PUT"])
def update_inspiration(inspiration_id):
    """Update an inspiration."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    # If content changed, re-classify
    if "content" in data and data["content"].strip():
        result = classifier.classify(data["content"])
        data["category"] = result.category
        data["tags"] = result.tags
        data["keywords"] = result.keywords
        data["confidence"] = result.confidence

    # Convert lists to JSON strings for storage
    if "tags" in data and isinstance(data["tags"], list):
        import json
        data["tags"] = json.dumps(data["tags"], ensure_ascii=False)
    if "keywords" in data and isinstance(data["keywords"], list):
        import json
        data["keywords"] = json.dumps(data["keywords"], ensure_ascii=False)

    updated = models.update_inspiration(inspiration_id, **data)
    if not updated:
        return jsonify({"error": "Inspiration not found or no changes."}), 404

    insp = models.get_inspiration(inspiration_id)
    return jsonify({"message": "更新成功", "inspiration": insp})


@app.route("/api/inspirations/<int:inspiration_id>", methods=["DELETE"])
def delete_inspiration(inspiration_id):
    """Delete an inspiration."""
    deleted = models.delete_inspiration(inspiration_id)
    if not deleted:
        return jsonify({"error": "Inspiration not found."}), 404
    return jsonify({"message": "已删除"})


# ---------------------------------------------------------------------------
# Topic API
# ---------------------------------------------------------------------------

@app.route("/api/topics", methods=["GET"])
def get_topics():
    """Get topic suggestions.

    Query params:
        status: Filter by status (new/approved/rejected/used)
        limit: Max results
    """
    status = request.args.get("status")
    limit = _get_int_arg("limit", 50, max_value=200)
    topics = models.get_topics(status=status, limit=limit)
    total = models.count_topics(status=status)

    return jsonify({
        "topics": topics,
        "total": total,
    })


@app.route("/api/topics/generate", methods=["POST"])
def generate_topics():
    """Manually trigger topic generation."""
    saved = topic_generator.generate_and_save_topics()
    return jsonify({
        "message": f"生成了 {len(saved)} 个新选题",
        "topics": saved,
    })


@app.route("/api/topics/<int:topic_id>/status", methods=["PUT"])
def update_topic_status(topic_id):
    """Update a topic's status.

    Request body: {"status": "approved" | "rejected" | "used"}
    """
    data = request.get_json()
    if not data or "status" not in data:
        return jsonify({"error": "Status is required."}), 400

    status = data["status"]
    if status not in ("new", "approved", "rejected", "used"):
        return jsonify({"error": "Invalid status."}), 400

    updated = models.update_topic_status(topic_id, status)
    if not updated:
        return jsonify({"error": "Topic not found."}), 404

    return jsonify({"message": "状态已更新"})


@app.route("/api/topics/<int:topic_id>", methods=["DELETE"])
def delete_topic(topic_id):
    """Delete a topic."""
    deleted = models.delete_topic(topic_id)
    if not deleted:
        return jsonify({"error": "Topic not found."}), 404
    return jsonify({"message": "已删除"})


# ---------------------------------------------------------------------------
# Stats & Settings API
# ---------------------------------------------------------------------------

@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Get dashboard statistics."""
    category_stats = models.get_category_stats()
    total_inspirations = models.count_inspirations(status="active")
    total_topics = models.count_topics()
    new_topics = models.count_topics(status="new")

    return jsonify({
        "total_inspirations": total_inspirations,
        "total_topics": total_topics,
        "new_topics": new_topics,
        "category_stats": category_stats,
    })


@app.route("/api/settings", methods=["GET"])
def get_settings():
    """Get all settings."""
    return jsonify(models.get_all_settings())


@app.route("/api/settings", methods=["PUT"])
def update_settings():
    """Update settings.

    Request body: {"key": "value", ...}
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    for key, value in data.items():
        models.set_setting(key, str(value))

    return jsonify({"message": "设置已保存", "settings": models.get_all_settings()})


@app.route("/api/scheduler/trigger", methods=["POST"])
def trigger_scheduler():
    """Manually trigger the auto-push scheduler."""
    scheduler.trigger_now()
    new_topics = models.count_topics(status="new")
    return jsonify({
        "message": "推送已触发",
        "new_topics": new_topics,
    })


# ---------------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    """Health check."""
    return jsonify({
        "status": "ok",
        "service": "Inspiro",
        "scheduler_running": scheduler._thread is not None and scheduler._thread.is_alive(),
    })


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Start the background scheduler
    scheduler.start()

    port = int(os.environ.get("PORT", 5000))
    print(f"\n  ✨ Inspiro - AI Inspiration Manager")
    print(f"  📍 Running at: http://localhost:{port}")
    print(f"  🔄 Auto-push scheduler: enabled\n")
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
