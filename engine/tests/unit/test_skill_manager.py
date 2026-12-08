"""
单测：项目级技能管理与双层检索引擎 (core/skill_manager.py)
验证：
1. 项目级与全局技能双层扫描与合并
2. 同名技能项目级覆盖全局级
3. 元数据强断言校验
4. 任务定向检索与 prompt 装载
5. 项目技能索引同步与 references/INDEX.yaml 对接
"""
import os
import sys
import json
import subprocess
import yaml

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.skill_manager import SkillManager, SkillValidationError


def _write_skill(base, layer, name, meta):
    d = os.path.join(base, layer, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "skill.yaml"), "w", encoding="utf-8") as f:
        yaml.dump(meta, f, allow_unicode=True)
    with open(os.path.join(d, "prompt.md"), "w", encoding="utf-8") as f:
        f.write(f"# prompt for {name}\n")
    return d


BASE_META = {
    "name": "demo_skill",
    "version": "1.0.0",
    "status": "stable",
    "invocation_mode": ["agent"],
    "description": "demo skill for testing",
    "exit_criteria": ["done"],
}


def test_two_layer_scan_and_project_override(tmp_path):
    # 全局层与项目层各放一个同名技能
    _write_skill(str(tmp_path), "gskills", "demo_skill", dict(BASE_META, title="GLOBAL"))
    _write_skill(str(tmp_path), "pskills", "demo_skill", dict(BASE_META, title="PROJECT"))
    _write_skill(str(tmp_path), "gskills", "only_global", dict(BASE_META, name="only_global", title="G1"))

    mgr = SkillManager(
        project_root=str(tmp_path),
        global_skills_dir="gskills",
        project_skills_dir="pskills",
    )
    skills = mgr.list_skills(include_global=True)
    assert len(skills) == 2  # demo_skill 去重 + only_global
    demo = [s for s in skills if s["name"] == "demo_skill"][0]
    assert demo["_layer"] == "project"
    assert demo["title"] == "PROJECT"

    only = mgr.get_skill("only_global")
    assert only["_layer"] == "global"


def test_validate_all_detects_missing_fields(tmp_path):
    bad = dict(BASE_META)
    bad.pop("exit_criteria")
    _write_skill(str(tmp_path), "pskills", "bad_skill", bad)
    mgr = SkillManager(
        project_root=str(tmp_path),
        global_skills_dir="gskills",
        project_skills_dir="pskills",
    )
    report = mgr.validate_all()
    assert report["is_valid"] is False
    assert any("exit_criteria" in issue for issue in report["issues"])


def test_find_for_task_and_load_prompt(tmp_path):
    meta = dict(BASE_META, name="api_skill", description="generate RESTful API with retry")
    _write_skill(str(tmp_path), "pskills", "api_skill", meta)
    mgr = SkillManager(
        project_root=str(tmp_path),
        global_skills_dir="gskills",
        project_skills_dir="pskills",
    )
    results = mgr.find_for_task("generate a RESTful API with retry")
    assert results and results[0]["name"] == "api_skill"
    assert "prompt for api_skill" in mgr.load_prompt("api_skill")


def test_find_for_task_chinese_task_hits_api_scaffold():
    """纯中文任务经 2-gram 分词后命中 api_scaffold 脚手架技能"""
    mgr = SkillManager(project_root=PROJECT_ROOT)
    results = mgr.find_for_task("编写接口脚手架并添加重试")
    assert "api_scaffold" in [s["name"] for s in results]


def test_find_for_task_chinese_task_hits_project_rule():
    """纯中文任务命中项目级技能 example_project_rule"""
    mgr = SkillManager(project_root=PROJECT_ROOT)
    results = mgr.find_for_task("接入新业务装载项目规约")
    assert "example_project_rule" in [s["name"] for s in results]


def test_sync_project_index(tmp_path):
    _write_skill(str(tmp_path), "pskills", "demo_skill", dict(BASE_META, title="Demo"))
    mgr = SkillManager(
        project_root=str(tmp_path),
        global_skills_dir="gskills",
        project_skills_dir="pskills",
    )
    result = mgr.sync_project_index()
    assert result["registered"] == 1
    with open(os.path.join(str(tmp_path), "pskills", "INDEX.yaml"), "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert data["skills"][0]["name"] == "demo_skill"


def test_real_project_skill_layer_valid():
    """真实项目：项目级技能元数据与架构规约均已登记且合法"""
    mgr = SkillManager(project_root=PROJECT_ROOT)
    report = mgr.validate_all()
    assert report["is_valid"] is True, report["issues"]
    assert report["project_skills"] >= 1
    assert mgr.get_skill("example_project_rule")["_layer"] == "project"

    # 项目技能索引已同步，随项目走
    with open(os.path.join(PROJECT_ROOT, "project_skills", "INDEX.yaml"), "r", encoding="utf-8") as f:
        pidx = yaml.safe_load(f)
    pids = [r["name"] for r in pidx["skills"]]
    assert "example_project_rule" in pids


def test_index_card_is_compact():
    """速览卡同时覆盖项目/全局两层，含全部技能名且足够紧凑"""
    mgr = SkillManager(project_root=PROJECT_ROOT)
    card = mgr.build_index_card()
    assert "项目级技能" in card
    assert "全局核心技能" in card
    expected = {s["name"] for s in mgr.list_skills(include_global=True)}
    for name in expected:
        assert name in card
    assert len(card.encode("utf-8")) < 2000


def test_index_json_machine_readable():
    """机器索引含全部技能，且不泄漏 prompt 全文"""
    mgr = SkillManager(project_root=PROJECT_ROOT)
    data = mgr.build_index_json()
    assert isinstance(data, dict)
    skills = data["skills"]
    assert isinstance(skills, list)
    expected = {s["name"] for s in mgr.list_skills(include_global=True)}
    assert {entry["name"] for entry in skills} == expected
    raw = json.dumps(data, ensure_ascii=False)
    assert "prompt for" not in raw
    for entry in skills:
        assert "prompt" not in entry
        assert entry["layer"] in ("project", "global")


def test_overview_cli_command():
    """overview 子命令可从项目根调用，输出标注两层"""
    proc = subprocess.run(
        [sys.executable, "tools/dev/skill_cli.py", "overview"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, proc.stderr
    assert "项目级" in proc.stdout
    assert "全局" in proc.stdout
