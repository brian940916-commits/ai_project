"""NCNU 機會雷達 — Flask 主程式。

階段一只搭骨架：路由先擺好、回傳 placeholder，確保 Flask 起得來、前端能對接。
爬蟲（scrape_school / search_web）、規劃（planner）、評分（ranker）之後分階段填進來。
所有對外 AI 呼叫日後都會包 try/except 並降級，這裡先不引入以免沒裝套件就起不來。
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from core import profile as profile_store

load_dotenv()

app = Flask(__name__)


# ---------- 頁面 ----------

@app.route("/")
def index():
    """首頁：表單 + 結果區（單頁應用）。"""
    return render_template("index.html")


@app.route("/about")
def about():
    """Gemini API key 申請教學頁（階段四補內容）。"""
    return render_template("about.html")


# ---------- Profile API ----------

@app.route("/api/profile", methods=["POST"])
def create_profile():
    """建立新 profile，回傳 user_id。"""
    form_data = request.get_json(silent=True) or {}
    new_profile = profile_store.create_from_form(form_data)
    profile_store.save(new_profile["user_id"], new_profile)
    return jsonify({"user_id": new_profile["user_id"], "profile": new_profile})


@app.route("/api/profile/<user_id>", methods=["GET"])
def get_profile(user_id):
    """載入舊 profile，不存在回 404。"""
    loaded = profile_store.load(user_id)
    if loaded is None:
        return jsonify({"error": "profile not found"}), 404
    return jsonify(loaded)


# ---------- 核心功能 ----------

@app.route("/api/check", methods=["POST"])
def check():
    """核心：載入 profile → 規劃 → 爬蟲+搜尋 → 評分 → 回結果。

    階段一先回 501 placeholder，串接邏輯在階段四補上。
    """
    return (
        jsonify(
            {
                "status": "not_implemented",
                "message": "核心搜尋流程將在階段四串接（planner → scrape/search → ranker）",
            }
        ),
        501,
    )


@app.route("/api/feedback", methods=["POST"])
def feedback():
    """記錄點擊 / 已申請 / 不感興趣，寫進 profile.history。

    階段一先回 501 placeholder。
    """
    return (
        jsonify({"status": "not_implemented", "message": "feedback 紀錄將在階段四補上"}),
        501,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
