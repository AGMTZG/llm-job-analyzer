# report.py
import json
from datetime import datetime

def load_analyzed(file: str = "jobs_analyzed.json") -> list:
    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    all_jobs = []
    for keyword, jobs in data.items():
        for job in jobs:
            job["_keyword"] = keyword
            all_jobs.append(job)
    return all_jobs

def rank_jobs(jobs: list) -> list:
    VEREDICTO_SCORE = {"aplicar": 3, "considerar": 2, "descartar": 1}
    SALARIO_SCORE   = {"alto": 3, "justo": 2, "sin_dato": 1, "bajo": 0}

    def score(job):
        analisis  = job.get("analisis", {})
        match     = analisis.get("match", {})
        salario   = analisis.get("salario_justo", {})
        red_flags = analisis.get("red_flags", {})

        s  = match.get("porcentaje", 0) * 0.6
        s += VEREDICTO_SCORE.get(match.get("veredicto", ""), 0) * 10
        s += SALARIO_SCORE.get(salario.get("veredicto", ""), 0) * 5
        s -= 15 if red_flags.get("tiene_flags") else 0
        return s

    return sorted(jobs, key=score, reverse=True)

def veredicto_badge(veredicto: str) -> str:
    badges = {
        "aplicar":    '<span class="badge badge-aplicar">Aplicar</span>',
        "considerar": '<span class="badge badge-considerar">Considerar</span>',
        "descartar":  '<span class="badge badge-descartar">Descartar</span>',
    }
    return badges.get(veredicto, '<span class="badge">?</span>')

def salario_badge(veredicto: str) -> str:
    badges = {
        "alto":    '<span class="badge badge-alto">Alto</span>',
        "justo":   '<span class="badge badge-justo">Justo</span>',
        "bajo":    '<span class="badge badge-bajo">Bajo</span>',
        "sin_dato":'<span class="badge badge-sin-dato">Sin dato</span>',
    }
    return badges.get(veredicto, '<span class="badge">?</span>')

def flags_html(red_flags: dict) -> str:
    if not red_flags.get("tiene_flags"):
        return '<p class="no-flags">Sin red flags</p>'
    lista = red_flags.get("lista", [])
    items = "".join(f"<li>{f}</li>" for f in lista)
    return f'<ul class="flags-list">{items}</ul>'

def tech_pills(tecnologias: list, css_class: str) -> str:
    return "".join(f'<span class="{css_class}">{t}</span>' for t in tecnologias)

def generate_html(jobs: list, top_n: int = 10) -> str:
    top = jobs[:top_n]
    now = datetime.now().strftime("%d %b %Y %H:%M")

    cards_html = ""
    for i, job in enumerate(top, 1):
        analisis  = job.get("analisis", {})
        match     = analisis.get("match", {})
        salario   = analisis.get("salario_justo", {})
        red_flags = analisis.get("red_flags", {})

        porcentaje   = match.get("porcentaje", 0)
        veredicto    = match.get("veredicto", "")
        brechas      = match.get("brechas", [])
        tech_match   = match.get("tecnologias_match", [])
        match_comment= match.get("comentario", "")
        sal_veredicto= salario.get("veredicto", "sin_dato")
        rango_mercado= salario.get("rango_mercado_mxn", "N/A")
        sal_comment  = salario.get("comentario", "")
        flag_comment = red_flags.get("comentario", "")
        url          = job.get("url") or "#"
        titulo       = job.get("titulo") or "Sin título"
        empresa      = job.get("empresa") or "Empresa no especificada"
        salario_raw  = job.get("salario") or "No especificado"
        keyword      = job.get("_keyword", "")

        # Barra de match
        bar_color = "#22c55e" if porcentaje >= 75 else "#f59e0b" if porcentaje >= 50 else "#ef4444"

        cards_html += f"""
        <div class="card rank-{i}">
            <div class="card-header">
                <div class="rank-badge">#{i}</div>
                <div class="card-title-block">
                    <h2><a href="{url}" target="_blank">{titulo}</a></h2>
                    <p class="empresa">{empresa}</p>
                </div>
                <div class="badges-block">
                    {veredicto_badge(veredicto)}
                    {salario_badge(sal_veredicto)}
                    <span class="badge badge-keyword">{keyword}</span>
                </div>
            </div>

            <div class="match-bar-container">
                <div class="match-bar-label">Match: <strong>{porcentaje}%</strong></div>
                <div class="match-bar-track">
                    <div class="match-bar-fill" style="width:{porcentaje}%; background:{bar_color}"></div>
                </div>
            </div>

            <div class="card-grid">
                <div class="card-section">
                    <h3>Salario</h3>
                    <p><strong>Ofertado:</strong> {salario_raw}</p>
                    <p><strong>Mercado:</strong> {rango_mercado}</p>
                    <p class="comment">{sal_comment}</p>
                </div>

                <div class="card-section">
                    <h3>Stack match</h3>
                    <div class="pills">{tech_pills(tech_match, "pill pill-match")}</div>
                    {"<h4>Brechas</h4><div class='pills'>" + tech_pills(brechas, "pill pill-gap") + "</div>" if brechas else ""}
                    <p class="comment">{match_comment}</p>
                </div>

                <div class="card-section">
                    <h3>Red Flags</h3>
                    {flags_html(red_flags)}
                    <p class="comment">{flag_comment}</p>
                </div>
            </div>
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Job Report — Top {top_n}</title>
<style>
  :root {{
    --bg: #0f0f13;
    --surface: #1a1a24;
    --surface2: #22222f;
    --border: #2e2e42;
    --text: #e2e2f0;
    --text-muted: #8888aa;
    --accent: #7c6af7;
    --green: #22c55e;
    --yellow: #f59e0b;
    --red: #ef4444;
    --blue: #38bdf8;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Segoe UI', system-ui, sans-serif;
    font-size: 14px;
    line-height: 1.6;
    padding: 32px 16px;
  }}

  .container {{ max-width: 900px; margin: 0 auto; }}

  header {{
    text-align: center;
    margin-bottom: 40px;
    padding-bottom: 24px;
    border-bottom: 1px solid var(--border);
  }}

  header h1 {{ font-size: 28px; color: var(--accent); margin-bottom: 6px; }}
  header p  {{ color: var(--text-muted); font-size: 13px; }}

  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 20px;
    transition: border-color 0.2s;
  }}
  .card:hover {{ border-color: var(--accent); }}
  .card.rank-1 {{ border-color: #f59e0b44; background: #1e1a10; }}
  .card.rank-2 {{ border-color: #9ca3af44; }}
  .card.rank-3 {{ border-color: #b45309aa; }}

  .card-header {{
    display: flex;
    align-items: flex-start;
    gap: 16px;
    margin-bottom: 16px;
    flex-wrap: wrap;
  }}

  .rank-badge {{
    background: var(--accent);
    color: white;
    font-weight: 700;
    font-size: 18px;
    width: 44px; height: 44px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
  }}
  .rank-1 .rank-badge {{ background: #f59e0b; }}
  .rank-2 .rank-badge {{ background: #9ca3af; }}
  .rank-3 .rank-badge {{ background: #b45309; }}

  .card-title-block {{ flex: 1; min-width: 0; }}
  .card-title-block h2 {{ font-size: 16px; margin-bottom: 4px; }}
  .card-title-block h2 a {{ color: var(--text); text-decoration: none; }}
  .card-title-block h2 a:hover {{ color: var(--accent); }}
  .empresa {{ color: var(--text-muted); font-size: 13px; }}

  .badges-block {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }}

  .badge {{
    font-size: 11px; font-weight: 600;
    padding: 3px 10px; border-radius: 20px;
    white-space: nowrap;
  }}
  .badge-aplicar    {{ background: #14532d; color: #4ade80; }}
  .badge-considerar {{ background: #451a03; color: #fbbf24; }}
  .badge-descartar  {{ background: #450a0a; color: #f87171; }}
  .badge-alto       {{ background: #1e3a5f; color: #7dd3fc; }}
  .badge-justo      {{ background: #14532d; color: #86efac; }}
  .badge-bajo       {{ background: #450a0a; color: #fca5a5; }}
  .badge-sin-dato   {{ background: #1e1e2e; color: #94a3b8; }}
  .badge-keyword    {{ background: #2e1065; color: #c4b5fd; }}

  .match-bar-container {{ margin-bottom: 20px; }}
  .match-bar-label {{ font-size: 12px; color: var(--text-muted); margin-bottom: 6px; }}
  .match-bar-track {{
    background: var(--surface2);
    border-radius: 8px; height: 8px; overflow: hidden;
  }}
  .match-bar-fill {{ height: 100%; border-radius: 8px; transition: width 1s ease; }}

  .card-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 16px;
  }}

  .card-section {{
    background: var(--surface2);
    border-radius: 8px;
    padding: 14px;
  }}
  .card-section h3 {{ font-size: 13px; margin-bottom: 10px; color: var(--text-muted); }}
  .card-section h4 {{ font-size: 12px; color: var(--text-muted); margin: 8px 0 4px; }}
  .card-section p  {{ font-size: 13px; margin-bottom: 4px; }}
  .comment {{ color: var(--text-muted); font-size: 12px; margin-top: 8px; font-style: italic; }}

  .pills {{ display: flex; flex-wrap: wrap; gap: 4px; }}
  .pill {{
    font-size: 11px; padding: 2px 8px;
    border-radius: 4px; font-weight: 500;
  }}
  .pill-match {{ background: #14532d; color: #4ade80; }}
  .pill-gap   {{ background: #450a0a; color: #fca5a5; }}

  .flags-list {{ padding-left: 16px; font-size: 12px; color: #fca5a5; }}
  .flags-list li {{ margin-bottom: 4px; }}
  .no-flags {{ font-size: 12px; color: var(--green); }}

  .summary-bar {{
    display: flex; gap: 16px; flex-wrap: wrap;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 24px;
    margin-bottom: 32px;
    justify-content: center;
  }}
  .summary-stat {{ text-align: center; }}
  .summary-stat .val {{ font-size: 24px; font-weight: 700; color: var(--accent); }}
  .summary-stat .lbl {{ font-size: 11px; color: var(--text-muted); margin-top: 2px; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>Job Analysis Report</h1>
    <p>Top {top_n} ofertas rankeadas por match con tu perfil · Generado el {now}</p>
  </header>

  <div class="summary-bar">
    {"".join(f'''
    <div class="summary-stat">
      <div class="val">{sum(1 for j in top if j.get("analisis",{}).get("match",{}).get("veredicto") == v)}</div>
      <div class="lbl">{label}</div>
    </div>''' for v, label in [("aplicar","Aplicar"),("considerar","Considerar"),("descartar","Descartar")])}
    <div class="summary-stat">
      <div class="val">{sum(1 for j in top if j.get("analisis",{}).get("red_flags",{}).get("tiene_flags"))}</div>
      <div class="lbl"> Con flags</div>
    </div>
  </div>

  {cards_html}
</div>
</body>
</html>"""

def generate_report(input_file: str = "jobs_analyzed.json", output_file: str = "report.html", top_n: int = 10):
    jobs = load_analyzed(input_file)
    ranked = rank_jobs(jobs)
    html = generate_html(ranked, top_n)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)

    print(f" Reporte generado: {output_file} ({len(ranked)} ofertas analizadas, top {top_n} mostradas)")

if __name__ == "__main__":
    generate_report()
