"""使用者 profile 的 JSON 讀寫。

每個使用者一個檔案 profiles/{user_id}.json，刻意不用資料庫（MVP 越簡單越好）。
這個模組沒有任何對外依賴（不碰 Gemini / 網路），所以可獨立單元測試，
也是「使用者填的資料會真實影響結果」這條設計原則的根：weights 在這裡換算。
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import date

PROFILE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "profiles")

# 想找什麼的四種類別，與表單拖曳排序一致
CATEGORIES = ["實習", "比賽", "獎學金", "講座"]
# priority_order 第 1～4 名對應的權重，名次越前面權重越高
WEIGHT_SCALE = [10, 8, 6, 3]


def _path(user_id: str) -> str:
    return os.path.join(PROFILE_DIR, f"{user_id}.json")


def _slugify(text: str) -> str:
    """把科系等中文字串轉成安全的檔名片段；中文保留，特殊符號換成 -。"""
    text = (text or "").strip()
    text = re.sub(r"[^\w一-鿿]+", "-", text)
    return text.strip("-").lower() or "user"


def weights_from_priority(priority_order: list[str]) -> dict[str, int]:
    """依使用者排的優先順序自動換算權重。

    名次越前面權重越高（10/8/6/3）；沒被排到的類別給最低分 1，
    避免完全為 0 而在 ranker 算分時整筆消失。
    """
    weights: dict[str, int] = {}
    for idx, cat in enumerate(priority_order or []):
        weights[cat] = WEIGHT_SCALE[idx] if idx < len(WEIGHT_SCALE) else 1
    for cat in CATEGORIES:
        weights.setdefault(cat, 1)
    return weights


def load(user_id: str) -> dict | None:
    """讀取既有 profile，不存在回傳 None（不 raise，讓上層決定要不要建新檔）。"""
    if not user_id:
        return None
    path = _path(user_id)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(user_id: str, profile: dict) -> None:
    """寫回 profile，順手更新 updated_at。"""
    os.makedirs(PROFILE_DIR, exist_ok=True)
    profile["updated_at"] = date.today().isoformat()
    with open(_path(user_id), "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)


def create_from_form(form_data: dict) -> dict:
    """從前端表單資料建立一份完整 profile。

    department_keywords 這階段先留空，之後由 planner/ranker 用 Gemini 從科系推論；
    若 AI 掛了也只是少了關鍵字擴充，不影響整體流程（降級不崩潰）。
    """
    today = date.today().isoformat()

    user_id = form_data.get("user_id") or _new_user_id(form_data)
    priority_order = form_data.get("priority_order") or list(CATEGORIES)

    return {
        "user_id": user_id,
        "department": form_data.get("department", ""),
        "department_keywords": form_data.get("department_keywords", []),
        "grade": form_data.get("grade", ""),
        "identity": form_data.get("identity", []),
        "skills": form_data.get("skills", []),
        "interests": form_data.get("interests", []),
        "extra_keywords": form_data.get("extra_keywords", []),
        "avoid": form_data.get("avoid", []),
        "priority_order": priority_order,
        "weights": weights_from_priority(priority_order),
        "history": {"clicked": [], "applied": [], "skipped": []},
        "last_check": None,
        "created_at": today,
        "updated_at": today,
    }


def _new_user_id(form_data: dict) -> str:
    """沒帶 user_id 時，用科系 + 年級 + 短亂碼組一個好記又不撞名的 ID。"""
    dept = _slugify(form_data.get("department", ""))
    grade = _slugify(form_data.get("grade", ""))
    suffix = uuid.uuid4().hex[:4]
    return "-".join(p for p in (dept, grade, suffix) if p)


if __name__ == "__main__":
    # 簡單自測：建檔 → 存 → 讀回 → 比對
    sample = create_from_form(
        {
            "department": "資訊管理學系",
            "grade": "大三",
            "identity": ["一般生"],
            "skills": ["Python", "SQL"],
            "interests": ["實習", "資料分析"],
            "avoid": ["保險業"],
            "priority_order": ["實習", "比賽", "獎學金", "講座"],
        }
    )
    print("建立 profile:", sample["user_id"])
    print("換算 weights:", sample["weights"])
    save(sample["user_id"], sample)
    loaded = load(sample["user_id"])
    assert loaded is not None and loaded["weights"] == sample["weights"]
    print("讀回成功，weights 一致 ✓")
    # 清掉測試檔
    os.remove(_path(sample["user_id"]))
    print("已清除測試檔 ✓")
