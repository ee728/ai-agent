"""
交互式HTML报告生成器 - 答辩核心展示物
生成单文件、自包含的HTML报告，浏览器双击即开
"""
import json
from datetime import datetime
from pathlib import Path


class HTMLReportGenerator:
    """交互式HTML报告生成器"""

    TEMPLATE_DIR = Path(__file__).parent / "templates"

    def generate(
        self,
        project_name: str,
        original_requirement: str,
        conclusions: list,
        final_delivery: str = "",
        domain: str = "ethercat",
    ) -> str:
        """生成完整的自包含HTML报告"""

        # 分类结论
        functional = [c for c in conclusions if _get_category(c) == "functional"]
        technical = [c for c in conclusions if _get_category(c) == "technical"]
        quality = [c for c in conclusions if _get_category(c) == "quality"]
        planning = [c for c in conclusions if _get_category(c) == "planning"]

        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>群策 · 分析报告 - {project_name}</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<style>
:root {{
  --bg: #0a0e1a; --surface: #111827; --surface2: #1a2235;
  --text: #e2e8f0; --text2: #94a3b8; --accent: #f59e0b;
  --blue: #4A90D9; --green: #27AE60; --orange: #E67E22; --purple: #8E44AD;
  --red: #ef4444; --yellow: #eab308;
}}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: 'Inter',-apple-system,BlinkMacSystemFont,sans-serif; background:var(--bg); color:var(--text); line-height:1.6; display:flex; }}
nav {{ width:240px; min-height:100vh; background:var(--surface); padding:24px 16px; position:fixed; top:0; left:0; bottom:0; overflow-y:auto; border-right:1px solid rgba(255,255,255,0.06); }}
nav h2 {{ font-size:18px; margin-bottom:24px; color:var(--accent); display:flex; align-items:center; gap:8px; }}
nav a {{ display:block; padding:8px 12px; color:var(--text2); text-decoration:none; border-radius:8px; margin-bottom:4px; font-size:14px; transition:all .2s; }}
nav a:hover,nav a.active {{ background:var(--surface2); color:var(--text); }}
main {{ margin-left:240px; flex:1; padding:40px 48px; max-width:1000px; }}
.header {{ margin-bottom:40px; padding-bottom:24px; border-bottom:2px solid rgba(255,255,255,0.08); }}
.header h1 {{ font-size:32px; font-weight:700; margin-bottom:8px; background:linear-gradient(135deg,var(--accent),var(--orange)); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}
.header .meta {{ color:var(--text2); font-size:14px; }}
.kpi-grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin-bottom:32px; }}
.kpi-card {{ background:var(--surface); border-radius:16px; padding:20px; text-align:center; border:1px solid rgba(255,255,255,0.06); }}
.kpi-card .num {{ font-size:36px; font-weight:700; }}
.kpi-card .label {{ font-size:13px; color:var(--text2); margin-top:4px; }}
.section {{ margin-bottom:40px; }}
.section h2 {{ font-size:22px; margin-bottom:16px; color:var(--accent); }}
.compare {{ display:grid; grid-template-columns:1fr 1fr; gap:24px; }}
.compare-box {{ background:var(--surface); border-radius:16px; padding:24px; border:1px solid rgba(255,255,255,0.06); }}
.compare-box.bad {{ border-left:3px solid var(--red); }}
.compare-box.good {{ border-left:3px solid var(--green); }}
.compare-box h3 {{ font-size:15px; margin-bottom:12px; }}
.conclusion-list {{ list-style:none; }}
.conclusion-list li {{ padding:8px 12px; background:var(--surface); border-radius:8px; margin-bottom:8px; font-size:14px; border-left:3px solid var(--blue); }}
.conclusion-list li.technical {{ border-left-color:var(--green); }}
.conclusion-list li.quality {{ border-left-color:var(--orange); }}
.conclusion-list li.planning {{ border-left-color:var(--purple); }}
.risk-table {{ width:100%; border-collapse:collapse; }}
.risk-table th,.risk-table td {{ padding:10px 14px; text-align:left; border-bottom:1px solid rgba(255,255,255,0.06); font-size:14px; }}
.risk-table th {{ color:var(--text2); font-weight:600; }}
.badge {{ display:inline-block; padding:2px 10px; border-radius:12px; font-size:12px; font-weight:600; }}
.badge-red {{ background:rgba(239,68,68,.2); color:var(--red); }}
.badge-yellow {{ background:rgba(234,179,8,.2); color:var(--yellow); }}
.badge-green {{ background:rgba(39,174,96,.2); color:var(--green); }}
footer {{ margin-top:40px; padding-top:16px; border-top:1px solid rgba(255,255,255,0.06); color:var(--text2); font-size:13px; text-align:center; }}
.ac-item {{ display:flex; align-items:flex-start; gap:12px; padding:8px 12px; background:var(--surface); border-radius:8px; margin-bottom:8px; }}
.ac-item input[type=checkbox] {{ margin-top:2px; accent-color:var(--green); }}
@media(max-width:768px){{ nav{{display:none}} main{{margin-left:0;padding:20px}} .kpi-grid{{grid-template-columns:repeat(2,1fr)}} .compare{{grid-template-columns:1fr}} }}
</style>
</head>
<body>
<nav>
  <h2>⚡ 群策</h2>
  <a href="#overview">📊 概览仪表盘</a>
  <a href="#compare">🔄 需求对比</a>
  <a href="#tasks">📋 任务清单</a>
  <a href="#ac">✅ 验收标准</a>
  <a href="#risks">⚠️ 风险矩阵</a>
  <a href="#trace">🔗 追溯矩阵</a>
</nav>
<main>
<div class="header">
  <h1>⚡ 群策 · 分析报告</h1>
  <div class="meta">项目: {project_name} | 领域: {domain} | 生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M")}</div>
</div>

<section id="overview" class="section">
  <h2>📊 概览仪表盘</h2>
  <div class="kpi-grid">
    <div class="kpi-card"><div class="num" style="color:var(--orange)">{len(functional)}</div><div class="label">功能点/模糊识别</div></div>
    <div class="kpi-card"><div class="num" style="color:var(--green)">{len(technical)}</div><div class="label">技术任务拆解</div></div>
    <div class="kpi-card"><div class="num" style="color:var(--orange)">{len(quality)}</div><div class="label">质量审查发现</div></div>
    <div class="kpi-card"><div class="num" style="color:var(--purple)">{len(planning)}</div><div class="label">规划结论</div></div>
  </div>
</section>

<section id="compare" class="section">
  <h2>🔄 需求对比</h2>
  <div class="compare">
    <div class="compare-box bad">
      <h3>📝 原始需求（模糊/不完整）</h3>
      <p style="color:var(--text2);white-space:pre-wrap;font-size:14px;">{_escape_html(original_requirement)}</p>
    </div>
    <div class="compare-box good">
      <h3>✨ 精炼后的完整交付包</h3>
      <div style="color:var(--text2);white-space:pre-wrap;font-size:14px;">{_escape_html(final_delivery[:3000] or "（Planner综合结论）")}</div>
    </div>
  </div>
</section>

<section id="tasks" class="section">
  <h2>📋 开发任务清单</h2>
  <ul class="conclusion-list">
    {_render_conclusions(technical)}
  </ul>
</section>

<section id="ac" class="section">
  <h2>✅ 验收标准（可勾选追踪）</h2>
  {_render_ac_items(quality)}
</section>

<section id="risks" class="section">
  <h2>⚠️ 风险矩阵</h2>
  {_render_risks(quality)}
</section>

<section id="trace" class="section">
  <h2>🔗 需求→任务 追溯链路</h2>
  <div style="background:var(--surface);border-radius:16px;padding:24px;">
    <ul class="conclusion-list">
      {_render_conclusions(functional[:10])}
    </ul>
    <div style="text-align:center;color:var(--text2);margin:16px 0;">⬇ 拆解为 ⬇</div>
    <ul class="conclusion-list">
      {_render_conclusions(technical[:10])}
    </ul>
    <div style="text-align:center;color:var(--text2);margin:16px 0;">⬇ 验收标准 ⬇</div>
    <ul class="conclusion-list">
      {_render_conclusions(quality[:10])}
    </ul>
  </div>
</section>

<footer>
  <p>由「群策」AI多智能体协同平台自动生成 | Baosight 2026 AI劳动竞赛</p>
</footer>
</main>
<script>
mermaid.initialize({{startOnLoad:true,theme:'dark'}});
// 简易导航高亮
document.querySelectorAll('nav a').forEach(a=>{{a.addEventListener('click',()=>{{document.querySelectorAll('nav a').forEach(x=>x.classList.remove('active'));a.classList.add('active')}})}});
// 验收标准状态持久化
document.querySelectorAll('.ac-item input[type=checkbox]').forEach(cb=>{{cb.addEventListener('change',()=>{{try{{localStorage.setItem('ac_'+cb.id,cb.checked)}}catch(e){{}}}});const saved=localStorage.getItem('ac_'+cb.id);if(saved==='true')cb.checked=true}});
</script>
</body>
</html>'''
        return html

    def save(self, project_name: str, original_requirement: str,
             conclusions: list, final_delivery: str = "",
             output_path: str = "", domain: str = "ethercat") -> str:
        """生成并保存HTML报告，返回文件路径"""
        html = self.generate(project_name, original_requirement,
                             conclusions, final_delivery, domain)
        if not output_path:
            from config import DATA_DIR
            output_path = str(DATA_DIR / "exports" / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_text(html, encoding="utf-8")
        return output_path


def _get_category(conclusion) -> str:
    """安全获取结论类别"""
    if hasattr(conclusion, 'category'):
        return conclusion.category.value if hasattr(conclusion.category, 'value') else str(conclusion.category)
    if isinstance(conclusion, dict):
        return conclusion.get('category', 'functional')
    return 'functional'


def _render_conclusions(conclusions: list) -> str:
    """渲染结论列表为HTML"""
    if not conclusions:
        return '<li style="color:var(--text2)">暂无</li>'
    items = []
    for c in conclusions[:20]:
        content = c.content if hasattr(c, 'content') else str(c.get('content', str(c)))
        cat = _get_category(c)
        items.append(f'<li class="{cat}">{_escape_html(content[:300])}</li>')
    return '\n'.join(items)


def _render_ac_items(quality_conclusions: list) -> str:
    """渲染验收标准为可勾选列表"""
    ac_items = [c for c in quality_conclusions
                if ('验收标准' in (c.content if hasattr(c, 'content') else str(c)))
                or ('AC-' in str(c))]
    if not ac_items:
        # 没有明确的验收标准时，使用所有quality结论
        ac_items = quality_conclusions[:10]
    items = []
    for i, c in enumerate(ac_items):
        content = c.content if hasattr(c, 'content') else str(c.get('content', str(c)))
        items.append(f'<div class="ac-item"><input type="checkbox" id="ac_{i}"><label for="ac_{i}">{_escape_html(content[:300])}</label></div>')
    return '\n'.join(items) if items else '<p style="color:var(--text2)">暂无验收标准</p>'


def _render_risks(conclusions: list) -> str:
    """渲染风险矩阵"""
    risk_items = [c for c in conclusions
                  if any(kw in (c.content if hasattr(c, 'content') else str(c))
                         for kw in ['风险', 'critical', 'Critical', '🔴', '🟠', '严重'])]
    if not risk_items:
        risk_items = conclusions[:8]
    rows = []
    for c in risk_items[:15]:
        content = c.content if hasattr(c, 'content') else str(c.get('content', str(c)))
        severity = 'high' if any(kw in content for kw in ['critical', '🔴', '致命', 'Critical']) else \
                   'medium' if any(kw in content for kw in ['major', '🟠', '重要', 'Major']) else 'low'
        badge_cls = {'high': 'badge-red', 'medium': 'badge-yellow', 'low': 'badge-green'}.get(severity, 'badge-green')
        badge_text = {'high': '高风险', 'medium': '中风险', 'low': '低风险'}.get(severity, '')
        rows.append(f'<tr><td>{_escape_html(content[:200])}</td><td><span class="badge {badge_cls}">{badge_text}</span></td></tr>')
    return f'<table class="risk-table"><thead><tr><th>风险描述</th><th>级别</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'


def _escape_html(text: str) -> str:
    """转义HTML特殊字符"""
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
