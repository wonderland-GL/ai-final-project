"""零依赖版 App：只用 Python 标准库启动一个本地 Web 界面。

用途：如果还没装 Streamlit，双击/命令直接跑：
    python standalone_app.py
然后浏览器打开 http://127.0.0.1:8765

它和 app.py 共用 core/ 与 data/teamup.db，功能对齐第一周 MVP。
"""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from core import seed, store
from core.matcher import MatchingEngine
from core.models import Project, Student


def student_dict(item: Student) -> dict:
    return {
        "id": item.id, "name": item.name, "major": item.major, "grade": item.grade,
        "skills": item.skills, "skill_level": item.skill_level,
        "interests": item.interests, "experience": item.experience,
        "hours": item.hours, "availability": item.availability,
        "roles": item.roles, "contact": item.contact,
    }


def project_dict(item: Project) -> dict:
    return {
        "id": item.id, "title": item.title, "ptype": item.ptype,
        "description": item.description, "core_skills": item.core_skills,
        "bonus_skills": item.bonus_skills, "roles": item.roles,
        "team_size": item.team_size, "hours": item.hours,
        "deadline": item.deadline, "competition_id": item.competition_id,
        "creator": item.creator,
    }


def team_dict(result) -> dict:
    return {
        "score": round(result.score, 4),
        "breakdown": {key: round(value, 4) for key, value in result.breakdown.items()},
        "covered_skills": result.covered_skills,
        "missing_skills": result.missing_skills,
        "covered_roles": result.covered_roles,
        "common_slots": result.common_slots,
        "reasons": result.reasons,
        "valid": result.valid,
        "members": [
            {
                "name": member.name, "major": member.major,
                "roles": member.roles, "skills": member.skills,
                "hours": member.hours, "grade": member.grade,
            }
            for member in result.members
        ],
    }


def build_state() -> dict:
    students = store.list_students()
    projects = store.list_projects()
    competitions = store.list_competitions()
    return {
        "counts": store.counts(),
        "students": [student_dict(item) for item in students],
        "projects": [project_dict(item) for item in projects],
        "competitions": [
            {
                "id": item.id, "name": item.name, "category": item.category,
                "intro": item.intro, "timeline": item.timeline,
                "knowledge": item.knowledge, "books": item.books,
            }
            for item in competitions
        ],
        "applications": store.list_applications(),
        "options": {
            "skills": seed.SKILLS,
            "interests": seed.INTERESTS,
            "roles": seed.ROLES,
            "availability": seed.AVAILABILITY,
        },
    }


def run_match(project_id: int) -> dict:
    students = store.list_students()
    projects = store.list_projects()
    competitions = store.list_competitions()
    project = next((item for item in projects if item.id == project_id), None)
    if project is None:
        raise ValueError("竞赛招募不存在")
    preferred = {
        item["student_id"]
        for item in store.list_applications()
        if item["project_id"] == project_id
    }
    engine = MatchingEngine(students, projects, competitions, preferred_ids=preferred)
    candidates = engine.candidate_scores(project)
    teams = engine.match_team(project, top_k=3)
    baseline = engine.baseline_team(project)
    return {
        "project": project_dict(project),
        "candidates": [
            {
                "name": item["student"].name,
                "major": item["student"].major,
                "score": round(item["score"], 4),
                "semantic": round(item["semantic"], 4),
                "skill": round(item["skill"], 4),
                "hours": round(item["hours"], 4),
            }
            for item in candidates[:10]
        ],
        "teams": [team_dict(item) for item in teams],
        "baseline": team_dict(baseline),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # 安静一点
        return

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/api/state":
            try:
                self._json(200, build_state())
            except Exception as exc:  # noqa: BLE001
                self._json(500, {"ok": False, "error": str(exc)})
        else:
            self._send(404, b"not found", "text/plain; charset=utf-8")

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._json(400, {"ok": False, "error": "JSON 格式错误"})
            return

        try:
            if path == "/api/student":
                student = Student(
                    id=payload.get("id"),
                    name=str(payload.get("name", "")).strip(),
                    major=str(payload.get("major", "")).strip(),
                    grade=str(payload.get("grade", "大二")),
                    skills=list(payload.get("skills", [])),
                    skill_level=int(payload.get("skill_level", 3)),
                    interests=list(payload.get("interests", [])),
                    experience=str(payload.get("experience", "")),
                    hours=int(payload.get("hours", 8)),
                    availability=list(payload.get("availability", [])),
                    roles=list(payload.get("roles", [])),
                    contact=str(payload.get("contact", "")),
                )
                if not student.name or not student.major or not student.skills:
                    raise ValueError("姓名、专业、技能不能为空")
                if student.id:
                    store.update_student(student)
                    self._json(200, {"ok": True, "id": student.id})
                else:
                    self._json(200, {"ok": True, "id": store.add_student(student)})
            elif path == "/api/project":
                project = Project(
                    id=None,
                    title=str(payload.get("title", "")).strip(),
                    ptype=str(payload.get("ptype", "创意")),
                    description=str(payload.get("description", "")).strip(),
                    core_skills=list(payload.get("core_skills", [])),
                    bonus_skills=list(payload.get("bonus_skills", [])),
                    roles=list(payload.get("roles", [])),
                    team_size=int(payload.get("team_size", 4)),
                    hours=int(payload.get("hours", 8)),
                    deadline=str(payload.get("deadline", "")),
                    competition_id=payload.get("competition_id") or None,
                    creator=str(payload.get("creator", "")),
                )
                if not project.title or not project.description or not project.core_skills:
                    raise ValueError("标题、简介、核心技能不能为空")
                self._json(200, {"ok": True, "id": store.add_project(project)})
            elif path == "/api/join":
                project_id = int(payload["project_id"])
                student_id = int(payload["student_id"])
                if not any(item.id == project_id for item in store.list_projects()):
                    raise ValueError("竞赛招募不存在")
                if not any(item.id == student_id for item in store.list_students()):
                    raise ValueError("学生不存在")
                added = store.join_project(project_id, student_id)
                self._json(200, {"ok": True, "added": added})
            elif path == "/api/leave":
                left = store.leave_project(
                    int(payload["project_id"]), int(payload["student_id"])
                )
                self._json(200, {"ok": True, "left": left})
            elif path == "/api/match":
                self._json(200, {"ok": True, **run_match(int(payload["project_id"]))})
            elif path == "/api/reset":
                seed.seed_demo(force=True)
                self._json(200, {"ok": True})
            else:
                self._send(404, b"not found", "text/plain; charset=utf-8")
        except Exception as exc:  # noqa: BLE001
            self._json(400, {"ok": False, "error": str(exc)})


HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>组队吧 · 校园竞赛组队</title>
<style>
:root{--ink:#16233b;--muted:#64748b;--line:#dbe3ef;--bg:#f5f7fb;--card:#fff;--accent:#2563eb;--accent2:#0ea5a6;--warn:#b45309;--ok:#15803d}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif}
a{color:var(--accent);text-decoration:none}
header{position:sticky;top:0;z-index:5;background:rgba(255,255,255,.93);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.wrap{max-width:1120px;margin:0 auto;padding:0 20px}
.top{display:flex;align-items:center;gap:24px;height:64px}
.logo{font-weight:800;font-size:19px;letter-spacing:.3px}.logo span{color:var(--accent)}
nav{display:flex;gap:18px;flex-wrap:wrap}nav a{color:var(--muted);font-weight:600;font-size:14px}
nav a:hover{color:var(--accent)}nav a.active{color:var(--accent)}
.profile-link{margin-left:auto;font-size:13px;color:var(--muted);border:1px solid var(--line);padding:6px 12px;border-radius:999px;background:#fff;font-weight:600}
.profile-link:hover,.profile-link.active{color:var(--accent);border-color:#bfdbfe;background:#eff6ff}
.page{display:none;padding:34px 0 8px}.page.active{display:block}
.page-title{font-size:28px;margin:0 0 6px;line-height:1.25}
.hero{padding:34px 0 10px}.hero h1{margin:0 0 8px;font-size:30px;line-height:1.25}.hero p{margin:0;color:var(--muted);max-width:760px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:22px 0 8px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.stat b{display:block;font-size:26px}.stat span{color:var(--muted);font-size:13px}
section{padding:26px 0 8px}section h2{font-size:21px;margin:0 0 4px}
.sub{color:var(--muted);margin:0 0 16px;font-size:14px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}
.card h3{margin:0 0 6px;font-size:16px}.card p{margin:6px 0;color:#334155}
.tags{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
.tag{background:#eef4ff;color:#1d4ed8;border-radius:999px;padding:2px 9px;font-size:12px}
.tag.gray{background:#f1f5f9;color:#475569}
.meta{color:var(--muted);font-size:13px}
button{font:inherit;border:0;border-radius:10px;padding:9px 14px;background:var(--accent);color:#fff;font-weight:700;cursor:pointer}
button.ghost{background:#eef2f7;color:#1e293b}button.small{padding:6px 10px;font-size:13px}
button:hover{filter:brightness(.96)}
input,select,textarea{width:100%;border:1px solid var(--line);border-radius:10px;padding:9px 10px;font:inherit;background:#fff;color:var(--ink)}
textarea{min-height:82px;resize:vertical}label{display:block;font-size:13px;color:#475569;margin:8px 0 4px;font-weight:600}
.row{display:grid;grid-template-columns:1fr 1fr;gap:12px}.row3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
form .actions{display:flex;gap:10px;margin-top:12px}
table{width:100%;border-collapse:collapse;font-size:13.5px}th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:top}
.student-table td:first-child,.student-table th:first-child{white-space:nowrap;width:86px}
.student-table td:nth-child(2),.student-table th:nth-child(2){white-space:nowrap;width:132px}
.tag{white-space:nowrap}
th{color:var(--muted);font-weight:700;font-size:12px}
.bar{display:grid;grid-template-columns:76px 1fr 44px;align-items:center;gap:8px;font-size:12.5px;margin:3px 0;color:#475569}
.bar .track{height:7px;background:#eef2f7;border-radius:99px;overflow:hidden}.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2));border-radius:99px}
.team{border:1px solid var(--line);border-radius:14px;padding:16px;margin:12px 0;background:var(--card)}
.team h3{margin:0;font-size:17px}.score{font-size:24px;font-weight:800;color:var(--accent)}
.project-card{margin:12px 0}
.project-head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
.time-badge{background:#ecfdf5;color:#047857;border:1px solid #a7f3d0;border-radius:999px;padding:3px 10px;font-size:12.5px;font-weight:700;white-space:nowrap}
.joined-badge{background:#dcfce7;color:#166534;border:1px solid #bbf7d0;border-radius:999px;padding:2px 9px;font-size:12px;font-weight:700;margin-left:6px}
button.danger{background:#dc2626}button.danger:hover{background:#b91c1c}
.back-btn{display:inline-flex;align-items:center;gap:6px;background:var(--accent);border:1px solid var(--accent);color:#fff;padding:10px 18px;border-radius:10px;font-weight:700;font-size:14px;box-shadow:0 2px 6px rgba(37,99,235,.25);margin-bottom:14px}
.back-btn:hover{background:#1d4ed8;border-color:#1d4ed8;color:#fff}
.project-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
button:disabled{background:#e2e8f0;color:#94a3b8;cursor:not-allowed}
.split{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.notice{background:#fff7ed;border:1px solid #fed7aa;color:#9a3412;border-radius:12px;padding:12px 14px;margin:10px 0;font-size:13.5px}
.okbox{background:#ecfdf5;border:1px solid #bbf7d0;color:#166534;border-radius:12px;padding:12px 14px;margin:10px 0;font-size:13.5px}
footer{color:var(--muted);font-size:12.5px;padding:26px 0 40px}
@media(max-width:820px){.stats{grid-template-columns:1fr 1fr}.grid,.split,.row,.row3{grid-template-columns:1fr}.top{height:auto;padding:12px 0;align-items:flex-start;flex-direction:column;gap:8px}}
</style>
</head>
<body>
<header><div class="wrap top">
  <div class="logo">🧩 组队<span>吧</span></div>
  <nav>
    <a href="#match" data-page="match">寻找竞赛队友</a>
    <a href="#projects" data-page="projects">发布竞赛招募</a>
    <a href="#competitions" data-page="competitions">竞赛资料库</a>
  </nav>
  <a class="profile-link" href="#students" data-page="students">学生档案</a>
</div></header>

<main class="wrap">
  <section id="students" class="page">
    <h2>学生档案</h2>
    <p class="sub">技能、兴趣、经历、时间，决定你被怎么匹配。</p>
    <div class="grid">
      <div class="card">
        <h3>新增档案</h3>
        <form id="student-form">
          <div class="row"><div><label>姓名</label><input name="name" required></div><div><label>专业</label><input name="major" required></div></div>
          <div class="row"><div><label>年级</label><select name="grade"><option>大一</option><option selected>大二</option><option>大三</option><option>大四</option><option>研究生</option></select></div><div><label>每周可投入小时</label><input name="hours" type="number" min="2" max="20" value="8"></div></div>
          <label>技能（可多选）</label><select name="skills" multiple size="6" required id="skill-options"></select>
          <label>兴趣方向（可多选）</label><select name="interests" multiple size="5" id="interest-options"></select>
          <label>项目经历</label><textarea name="experience" placeholder="做过什么、负责什么、结果如何"></textarea>
          <div class="row"><div><label>空闲时段</label><select name="availability" multiple size="5" id="availability-options"></select></div><div><label>偏好角色</label><select name="roles" multiple size="5" id="role-options"></select></div></div>
          <label>联系方式（可留空）</label><input name="contact">
          <div class="actions"><button type="submit">保存档案</button><button type="reset" class="ghost">清空</button></div>
        </form>
      </div>
      <div class="card">
        <h3>现有档案</h3>
        <div id="student-list" class="meta">加载中…</div>
      </div>
    </div>
  </section>

  <section id="projects" class="page">
    <h2>发布竞赛招募</h2>
    <p class="sub">写清“缺什么角色、每周多少时间”，系统才知道该补谁。</p>
    <div class="grid">
      <div class="card">
        <h3>新竞赛招募</h3>
        <form id="project-form">
          <div class="row"><div><label>竞赛名称</label><input name="title" required></div><div><label>类型（第一周仅竞赛）</label><select name="ptype"><option selected>竞赛</option></select></div></div>
          <label>竞赛简介与目标</label><textarea name="description" required></textarea>
          <div class="row"><div><label>核心技能（缺了做不成）</label><select name="core_skills" multiple size="5" id="core-options" required></select></div><div><label>加分技能</label><select name="bonus_skills" multiple size="5" id="bonus-options"></select></div></div>
          <div class="row"><div><label>需要角色</label><select name="roles" multiple size="5" id="project-role-options"></select></div><div><label>关联竞赛</label><select name="competition_id" id="competition-options"><option value="">不关联</option></select></div></div>
          <div class="row3"><div><label>人数</label><input name="team_size" type="number" min="2" max="6" value="3"></div><div><label>每周小时</label><input name="hours" type="number" min="2" max="20" value="8"></div><div><label>截止</label><input name="deadline" value="2026-03-31"></div></div>
          <label>发起人</label><input name="creator">
          <div class="actions"><button type="submit">发布招募</button></div>
        </form>
      </div>
      <div class="card">
        <h3>在招竞赛</h3>
        <div id="project-list" class="meta">加载中…</div>
      </div>
    </div>
  </section>

  <section id="match" class="page active">
    <h1 class="page-title">寻找竞赛队友</h1>
    <p class="sub">下面是全部在招竞赛，标了每周需要的时间。先选“我是谁”，再决定加入或暂不。</p>

    <div class="card" style="margin-bottom:12px">
      <div class="row">
        <div><label>我是谁</label><select id="current-student"></select></div>
        <div style="display:flex;align-items:flex-end"><button class="ghost" id="restore-skipped">恢复已跳过</button></div>
      </div>
      <div class="meta" id="join-hint">加入会记录到竞赛；暂不只会从你的列表里隐藏。</div>
    </div>

    <div id="join-projects"></div>
  </section>

  <section id="project-match" class="page">
    <a class="back-btn" href="#match" data-page="match">← 返回寻找竞赛队友</a>
    <h1 class="page-title" id="pm-title">组队方案</h1>
    <div class="meta" id="pm-meta"></div>
    <div id="pm-result"></div>
  </section>

  <section id="competitions" class="page">
    <h2>竞赛资料库</h2>
    <p class="sub">比赛简介、时间节点、所需知识、推荐书籍。</p>
    <div id="competition-list"></div>
  </section>

  <footer>
    <div>组队吧 · 第一周 MVP｜数据保存在本地 data/teamup.db｜<a href="/api/state" target="_blank">查看 JSON</a></div>
  </footer>
</main>

<script>
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let STATE = null;
let matchToken = 0;

async function api(path, data) {
  const res = await fetch(path, data ? {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)} : {});
  const json = await res.json();
  if (!res.ok || json.ok === false) throw new Error(json.error || "请求失败");
  return json;
}

function fillSelect(sel, values) {
  sel.innerHTML = values.map(v => `<option value="${esc(v)}">${esc(v)}</option>`).join("");
}
function selected(sel) { return Array.from(sel.selectedOptions).map(o => o.value); }

function renderStats() {
  const c = STATE.counts;
  $("#stats").innerHTML = `
    <div class="stat"><b>${c.students}</b><span>学生档案</span></div>
    <div class="stat"><b>${c.projects}</b><span>在招竞赛</span></div>
    <div class="stat"><b>${c.competitions}</b><span>竞赛资料</span></div>
    <div class="stat"><b>组合</b><span>团队级匹配</span></div>`;
}

function renderStudents() {
  if (!STATE.students.length) { $("#student-list").textContent = "还没有档案。"; return; }
  $("#student-list").innerHTML = `<table class="student-table"><thead><tr><th>姓名</th><th>专业</th><th>技能</th><th>时间</th></tr></thead><tbody>` +
    STATE.students.map(s => `<tr><td><b>${esc(s.name)}</b><div class="meta">${esc(s.grade)}</div></td><td>${esc(s.major)}</td><td>${s.skills.map(k=>`<span class="tag">${esc(k)}</span>`).join(" ")}</td><td>${s.hours}h/周</td></tr>`).join("") + `</tbody></table>`;
}

function renderProjects() {
  if (!STATE.projects.length) { $("#project-list").textContent = "还没有竞赛招募。"; return; }
  $("#project-list").innerHTML = STATE.projects.map(p => `
    <div style="padding:10px 0;border-bottom:1px solid var(--line)">
      <b>${esc(p.title)}</b> <span class="tag gray">${esc(p.ptype)}</span>
      <div class="meta">${esc(p.description).slice(0,90)}…</div>
      <div class="tags">${p.core_skills.map(k=>`<span class="tag">${esc(k)}</span>`).join("")}</div>
      <div class="meta">${p.team_size} 人 · ${p.hours}h/周 · 截止 ${esc(p.deadline)}</div>
      <button class="small ghost" onclick="goMatch(${p.id})">看组队</button>
    </div>`).join("");
}

function renderCompetitions() {
  $("#competition-list").innerHTML = STATE.competitions.map(c => `
    <div class="card" style="margin:12px 0">
      <h3>${esc(c.name)} <span class="tag gray">${esc(c.category)}</span></h3>
      <p class="meta">${esc(c.intro)}</p>
      <div class="split">
        <div><b>时间节点</b><table><tbody>${c.timeline.map(t=>`<tr><td>${esc(t.stage)}</td><td>${esc(t.time)}</td></tr>`).join("")}</tbody></table></div>
        <div><b>所需知识</b><div class="tags">${c.knowledge.map(k=>`<span class="tag">${esc(k)}</span>`).join("")}</div>
        <b>推荐书籍</b><table><tbody>${c.books.map(b=>`<tr><td><b>${esc(b.title)}</b><div class="meta">${esc(b.author)} · ${esc(b.why)}</div></td></tr>`).join("")}</tbody></table></div>
      </div>
    </div>`).join("");
}

function renderMatchSelect() {
  const sel2 = $("#competition-options");
  sel2.innerHTML = `<option value="">不关联</option>` + STATE.competitions.map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join("");
}

function initCurrentStudent() {
  const sel = $("#current-student");
  if (!STATE.students.length) {
    sel.innerHTML = `<option value="">还没有学生档案</option>`;
    return;
  }
  const saved = localStorage.getItem("teamup_student_id");
  sel.innerHTML = STATE.students.map(s => `<option value="${s.id}">${esc(s.name)} · ${esc(s.major)}</option>`).join("");
  if (saved && STATE.students.some(s => String(s.id) === saved)) sel.value = saved;
  sel.onchange = () => {
    localStorage.setItem("teamup_student_id", sel.value);
    renderJoinProjects();
  };
}

function skippedSet() {
  try { return new Set(JSON.parse(localStorage.getItem("teamup_skipped") || "[]")); }
  catch (e) { return new Set(); }
}

function renderJoinProjects() {
  const sid = Number($("#current-student").value || 0);
  const applications = STATE.applications || [];
  const joined = new Set(applications.filter(a => a.student_id === sid).map(a => a.project_id));
  const skipped = skippedSet();
  const list = STATE.projects.filter(p => !skipped.has(p.id));

  if (!list.length) {
    $("#join-projects").innerHTML = `<div class="notice">所有竞赛都被你“暂不”了，点上面的“恢复已跳过”。</div>`;
    return;
  }

  $("#join-projects").innerHTML = list.map(p => {
    const count = applications.filter(a => a.project_id === p.id).length;
    const isJoined = joined.has(p.id);
    return `<div class="card project-card">
      <div class="project-head">
        <h3>${esc(p.title)} <span class="tag gray">${esc(p.ptype)}</span>${isJoined ? '<span class="joined-badge">已加入</span>' : ""}</h3>
        <span class="time-badge">需要 ${p.hours} 小时/周</span>
      </div>
      <p>${esc(p.description)}</p>
      <div class="tags">${p.core_skills.map(k=>`<span class="tag">${esc(k)}</span>`).join("")}</div>
      <div class="meta">${p.team_size} 人 · 截止 ${esc(p.deadline)} · 已加入 ${count} 人${isJoined ? " · 你已加入" : ""} · 角色：${p.roles.map(esc).join("、") || "—"}</div>
      <div class="project-actions">
        ${isJoined
          ? `<button class="ghost" onclick="matchFor(${p.id})">查看组队方案</button>
             <button class="danger" onclick="leaveProject(${p.id}, this)">退出</button>`
          : `<button onclick="joinProject(${p.id})">加入竞赛</button>
             <button class="ghost" onclick="skipProject(${p.id})">暂不</button>
             <button class="ghost" onclick="matchFor(${p.id})">查看组队方案</button>`}
      </div>
    </div>`;
  }).join("");
}

async function joinProject(id) {
  const sid = Number($("#current-student").value || 0);
  if (!sid) { alert("请先在右上角“学生档案”里创建或选择学生"); return; }
  try {
    const result = await api("/api/join", {project_id: id, student_id: sid});
    await load();
    alert(result.added ? "已加入竞赛" : "你已经加入过了");
  } catch (e) { alert("加入失败：" + e.message); }
}

async function leaveProject(id, button) {
  const sid = Number($("#current-student").value || 0);
  if (!sid) { alert("请先选择学生"); return; }
  if (button) { button.disabled = true; button.textContent = "退出中…"; }
  try {
    await api("/api/leave", {project_id: id, student_id: sid});
    await load();
    alert("已退出竞赛");
  } catch (e) {
    if (button) { button.disabled = false; button.textContent = "退出"; }
    alert("退出失败：" + e.message);
  }
}

function skipProject(id) {
  const set = skippedSet();
  set.add(id);
  localStorage.setItem("teamup_skipped", JSON.stringify([...set]));
  renderJoinProjects();
}

async function matchFor(id) {
  const project = STATE.projects.find(p => p.id === id);
  if (!project) return;
  const token = ++matchToken;
  showPage("project-match", false);
  $("#pm-title").textContent = project.title;
  $("#pm-meta").innerHTML = `需要 ${project.hours} 小时/周 · ${project.team_size} 人 · 截止 ${esc(project.deadline)} · ${project.ptype}`;
  $("#pm-result").innerHTML = `<div class="meta">计算中…</div>`;
  try {
    const data = await api("/api/match", {project_id: id});
    if (token !== matchToken) return;
    if (Number(data.project.id) !== Number(id)) return;
    $("#pm-result").innerHTML = matchHTML(data);
    window.scrollTo({top: 0, behavior: "smooth"});
  } catch (e) {
    if (token === matchToken) {
      $("#pm-result").innerHTML = `<div class="notice">生成失败：${esc(e.message)}</div>`;
    }
  }
}

function teamCard(t, i) {
  const bars = Object.entries(t.breakdown).map(([k,v]) => `
    <div class="bar"><span>${esc(k)}</span><div class="track"><i style="width:${Math.round(v*100)}%"></i></div><b>${Math.round(v*100)}%</b></div>`).join("");
  const members = t.members.map(m => `<tr><td><b>${esc(m.name)}</b><div class="meta">${esc(m.major)} · ${esc(m.grade)}</div></td><td>${m.roles.map(r=>`<span class="tag gray">${esc(r)}</span>`).join(" ")}</td><td>${m.skills.map(s=>`<span class="tag">${esc(s)}</span>`).join(" ")}</td><td>${m.hours}h</td></tr>`).join("");
  return `<div class="team">
    <div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px">
      <h3>方案 ${i} ${t.valid ? "" : '<span class="tag gray">覆盖不足</span>'}</h3>
      <div class="score">${t.score.toFixed(3)}</div>
    </div>
    <table><thead><tr><th>成员</th><th>角色</th><th>技能</th><th>时间</th></tr></thead><tbody>${members}</tbody></table>
    <div class="split" style="margin-top:12px"><div>${bars}</div><div>
      ${t.common_slots.length ? `<p><b>共同空闲</b>：${t.common_slots.map(esc).join("、")}</p>` : `<p><b>共同空闲</b>：没有完全重合，需要再约</p>`}
      ${t.missing_skills.length ? `<div class="notice">仍缺：${t.missing_skills.map(esc).join("、")}</div>` : `<div class="okbox">核心技能已覆盖</div>`}
      <p><b>为什么是这套</b></p><ul>${t.reasons.map(r=>`<li>${esc(r)}</li>`).join("")}</ul>
    </div></div>
  </div>`;
}

function matchHTML(data) {
  const best = data.teams[0];
  const b = data.baseline;
  const cmp = `<div class="card"><h3>为什么不是“个人分前 N 名”？</h3>
    <table><thead><tr><th>方案</th><th>团队分</th><th>技能覆盖</th><th>角色完整</th><th>成员贡献</th></tr></thead><tbody>
      <tr><td>直接取个人分前 N 名</td><td>${b.score.toFixed(3)}</td><td>${Math.round(b.breakdown["技能覆盖"]*100)}%</td><td>${Math.round(b.breakdown["角色完整"]*100)}%</td><td>${Math.round(b.breakdown["成员贡献"]*100)}%</td></tr>
      <tr><td><b>组合优化（推荐）</b></td><td><b>${best.score.toFixed(3)}</b></td><td><b>${Math.round(best.breakdown["技能覆盖"]*100)}%</b></td><td>${Math.round(best.breakdown["角色完整"]*100)}%</td><td>${Math.round(best.breakdown["成员贡献"]*100)}%</td></tr>
    </tbody></table>
    ${best.breakdown["技能覆盖"] > b.breakdown["技能覆盖"] ? `<div class="okbox">组合优化用更完整的技能覆盖，换掉了“个人分高但不补位”的人。</div>` : `<div class="notice">这个竞赛两种方式覆盖相同，组合优化仍然保证角色和时间匹配。</div>`}
  </div>`;
  return cmp + data.teams.map((t,i)=>teamCard(t,i+1)).join("");
}

async function goMatch(id) {
  await matchFor(id);
}

function showPage(name, scroll = true) {
  const pages = ["match", "project-match", "projects", "competitions", "students"];
  if (!pages.includes(name)) name = "match";
  if (name !== "project-match") {
    matchToken += 1;
    const result = $("#pm-result");
    if (result) result.innerHTML = "";
    const title = $("#pm-title");
    if (title) title.textContent = "组队方案";
    const meta = $("#pm-meta");
    if (meta) meta.textContent = "";
  }
  const navName = name === "project-match" ? "match" : name;
  document.querySelectorAll("main > section.page").forEach(el => {
    el.classList.toggle("active", el.id === name);
  });
  document.querySelectorAll("[data-page]").forEach(link => {
    link.classList.toggle("active", link.dataset.page === navName);
  });
  if (scroll) window.scrollTo({top: 0, behavior: "smooth"});
}

async function load() {
  STATE = await api("/api/state");
  fillSelect($("#skill-options"), STATE.options.skills);
  fillSelect($("#interest-options"), STATE.options.interests);
  fillSelect($("#availability-options"), STATE.options.availability);
  fillSelect($("#role-options"), STATE.options.roles);
  fillSelect($("#core-options"), STATE.options.skills);
  fillSelect($("#bonus-options"), STATE.options.skills);
  fillSelect($("#project-role-options"), STATE.options.roles);
  renderStudents(); renderProjects(); renderCompetitions(); renderMatchSelect();
  initCurrentStudent(); renderJoinProjects();

  const params = new URLSearchParams(location.search);
  const initial = params.get("page") || location.hash.replace("#", "") || "match";
  showPage(initial, false);

  const preset = params.get("project");
  if (preset) {
    await matchFor(Number(preset));
  }
}

document.querySelectorAll("[data-page]").forEach(link => {
  link.addEventListener("click", (e) => {
    e.preventDefault();
    showPage(link.dataset.page);
    history.replaceState(null, "", "#" + link.dataset.page);
  });
});

$("#student-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const payload = {
    name:f.elements.name.value, major:f.elements.major.value, grade:f.elements.grade.value,
    hours:Number(f.elements.hours.value), skills:selected(f.elements.skills),
    interests:selected(f.elements.interests), experience:f.elements.experience.value,
    availability:selected(f.elements.availability), roles:selected(f.elements.roles),
    contact:f.elements.contact.value,
  };
  try { await api("/api/student", payload); f.reset(); await load(); alert("档案已保存"); }
  catch (err) { alert("保存失败：" + err.message); }
});

$("#project-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const payload = {
    title:f.elements.title.value, ptype:f.elements.ptype.value,
    description:f.elements.description.value,
    core_skills:selected(f.elements.core_skills),
    bonus_skills:selected(f.elements.bonus_skills),
    roles:selected(f.elements.roles), team_size:Number(f.elements.team_size.value),
    hours:Number(f.elements.hours.value), deadline:f.elements.deadline.value,
    competition_id:f.elements.competition_id.value, creator:f.elements.creator.value,
  };
  try { await api("/api/project", payload); f.reset(); await load(); alert("招募已发布"); }
  catch (err) { alert("发布失败：" + err.message); }
});

$("#restore-skipped").addEventListener("click", () => {
  localStorage.removeItem("teamup_skipped");
  renderJoinProjects();
});

load().catch(err => { document.body.innerHTML = `<pre style="padding:24px;color:#b91c1c">加载失败：${esc(err.message)}</pre>`; });
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    seed.seed_demo()
    url = f"http://127.0.0.1:{args.port}"
    print(f"组队吧已启动：{url}")
    print("按 Ctrl+C 停止。")
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
