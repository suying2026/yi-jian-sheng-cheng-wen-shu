"""JSON 文件持久化存储（简易数据库替代）"""

import json
import os
import shutil
import uuid
from datetime import datetime
from typing import Optional

from .models import Case


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "user_data")
TEMPLATES_DIR = os.path.join(DATA_DIR, "templates")
OUTPUT_DIR = os.path.join(DATA_DIR, "output")
CASES_FILE = os.path.join(DATA_DIR, "cases.json")
TEMPLATES_INDEX = os.path.join(DATA_DIR, "templates_index.json")


def _ensure_dirs():
    for d in [TEMPLATES_DIR, OUTPUT_DIR]:
        os.makedirs(d, exist_ok=True)


def _load_json(path: str, default=None):
    if not os.path.exists(path):
        return default or {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return default or {}


def _save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ─── 模板管理 ─────────────────────────────────────────────────────

def save_template(file_obj, filename: str, mode: str = "auto", party_type: str = "all") -> dict:
    """保存上传的模板文件"""
    _ensure_dirs()
    # 避免重名
    base, ext = os.path.splitext(filename)
    dest = os.path.join(TEMPLATES_DIR, filename)
    counter = 1
    while os.path.exists(dest):
        dest = os.path.join(TEMPLATES_DIR, f"{base}_{counter}{ext}")
        counter += 1

    file_obj.save(dest)

    # 更新索引
    index = _load_json(TEMPLATES_INDEX, {})
    tid = str(uuid.uuid4())[:8]
    index[tid] = {
        "id": tid,
        "filename": os.path.basename(dest),
        "original_name": filename,
        "path": dest,
        "size": os.path.getsize(dest),
        "mode": mode,          # auto / per_client(每委托人一份) / per_case(整案一份)
        "party_type": party_type,  # all / individual / company
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    _save_json(TEMPLATES_INDEX, index)
    return index[tid]


def detect_template_mode(placeholders: list[str]) -> str:
    """
    根据占位符自动判断生成模式：
    - 含"委托人/受托人"变量 → per_client（每委托人一份）
    - 含"甲方列表" → per_case（整案一份，甲方循环）
    - 默认 per_case
    """
    ph_set = set(placeholders)
    if any('委托人' in p or '受托人' in p for p in ph_set):
        return "per_client"
    if '甲方列表' in ph_set:
        return "per_case"
    return "per_case"


def register_existing_template(path: str, mode: str = "auto", party_type: str = "all") -> dict:
    """注册一个已存在于模板目录的文件（用于导入改造后的模板）"""
    _ensure_dirs()
    filename = os.path.basename(path)
    index = _load_json(TEMPLATES_INDEX, {})

    # 同名已注册则跳过
    for t in index.values():
        if t.get("filename") == filename:
            return t

    tid = str(uuid.uuid4())[:8]
    index[tid] = {
        "id": tid,
        "filename": filename,
        "original_name": filename,
        "path": path,
        "size": os.path.getsize(path),
        "mode": mode,
        "party_type": party_type,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    _save_json(TEMPLATES_INDEX, index)
    return index[tid]


def update_template_settings(template_id: str, mode: Optional[str] = None, party_type: Optional[str] = None):
    """更新模板的生成模式和适用当事人类型"""
    index = _load_json(TEMPLATES_INDEX, {})
    if template_id in index:
        if mode:
            index[template_id]["mode"] = mode
        if party_type:
            index[template_id]["party_type"] = party_type
        _save_json(TEMPLATES_INDEX, index)
        return True
    return False


def list_templates() -> list[dict]:
    """列出所有已上传模板"""
    index = _load_json(TEMPLATES_INDEX, {})
    return list(index.values())


def get_template(template_id: str) -> Optional[dict]:
    """获取单个模板信息"""
    index = _load_json(TEMPLATES_INDEX, {})
    return index.get(template_id)


def get_template_by_filename(filename: str) -> Optional[dict]:
    """通过文件名查找模板"""
    index = _load_json(TEMPLATES_INDEX, {})
    for t in index.values():
        if t["filename"] == filename:
            return t
    return None


def delete_template(template_id: str) -> bool:
    """删除模板文件及索引"""
    index = _load_json(TEMPLATES_INDEX, {})
    if template_id not in index:
        return False
    info = index[template_id]
    if os.path.exists(info["path"]):
        os.remove(info["path"])
    del index[template_id]
    _save_json(TEMPLATES_INDEX, index)
    return True


def update_template_placeholders(template_id: str, placeholders: list[str]):
    """更新模板的占位符信息"""
    index = _load_json(TEMPLATES_INDEX, {})
    if template_id in index:
        index[template_id]["placeholders"] = placeholders
        index[template_id]["placeholder_count"] = len(placeholders)
        _save_json(TEMPLATES_INDEX, index)


# ─── 案件管理 ─────────────────────────────────────────────────────

def save_case(case: Case):
    """保存案件（新建或更新）"""
    _ensure_dirs()
    cases = _load_json(CASES_FILE, {})
    if not case.id:
        case.id = str(uuid.uuid4())[:8]
    if not case.created_at:
        case.created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    cases[case.id] = case.to_dict()
    _save_json(CASES_FILE, cases)
    return case


def get_case(case_id: str) -> Optional[Case]:
    """获取案件"""
    cases = _load_json(CASES_FILE, {})
    data = cases.get(case_id)
    if data:
        return Case.from_dict(data)
    return None


def list_cases() -> list[Case]:
    """列出所有案件"""
    cases = _load_json(CASES_FILE, {})
    result = []
    for cid, cdata in cases.items():
        result.append(Case.from_dict(cdata))
    # 按创建时间倒排
    result.sort(key=lambda c: c.created_at, reverse=True)
    return result


def delete_case(case_id: str) -> bool:
    """删除案件"""
    cases = _load_json(CASES_FILE, {})
    if case_id not in cases:
        return False
    del cases[case_id]
    _save_json(CASES_FILE, cases)
    return True


# ─── 输出文件管理 ─────────────────────────────────────────────────

def get_output_path(template_name: str, case_name: str) -> str:
    """生成输出文件路径"""
    _ensure_dirs()
    base, ext = os.path.splitext(template_name)
    filename = f"{case_name}-{base}{ext}"
    return os.path.join(OUTPUT_DIR, filename)


def list_output_files() -> list[str]:
    """列出所有已生成的文件"""
    _ensure_dirs()
    return sorted(os.listdir(OUTPUT_DIR), reverse=True)
