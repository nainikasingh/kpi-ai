# logic/formatter.py
from typing import List, Dict, Any
import html

def text_list_from_dept_groups(groups: List[Dict[str,Any]]) -> str:
    lines = []
    for g in groups:
        lines.append(f"{g.get('_id','Unknown')} — {g.get('count',0)} KPIs:")
        for k in g.get('under_kpis', g.get('over_kpis', [])):
            lines.append(f"  • {k.get('kpi')} : {k.get('value')} (Target: {k.get('target')})")
        lines.append("")  # blank line
    return "\n".join(lines)

def html_table_unachieved(items: List[Dict[str,Any]]) -> str:
    # items: list of {kpi_name, department, target, value, gap, date}
    rows = ""
    for it in items:
        rows += "<tr>"
        rows += f"<td>{html.escape(it.get('kpi_name','-'))}</td>"
        rows += f"<td>{html.escape(str(it.get('department','-')))}</td>"
        rows += f"<td>{it.get('target','-')}</td>"
        rows += f"<td>{it.get('value','-')}</td>"
        rows += f"<td>{it.get('gap','-')}</td>"
        rows += f"<td>{it.get('date','-')}</td>"
        rows += "</tr>"
    html_table = f"""
    <style>
      table.kpi {{ border-collapse: collapse; width: 100%; font-family: Arial, sans-serif; }}
      table.kpi th, table.kpi td {{ border:1px solid #ddd; padding:6px; text-align:center; }}
      table.kpi th {{ background:#f4f6f8; }}
    </style>
    <table class="kpi">
      <thead><tr><th>KPI</th><th>Department</th><th>Target</th><th>Actual</th><th>Gap</th><th>Date</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
    """
    return html_table

def html_css_bar_chart(labels: List[str], values: List[float], width_px: int = 700) -> str:
    """
    Simple CSS-only horizontal bars using percentages (scaled).
    """
    if not values:
        return "<p>No data for chart</p>"

    maxv = max(values) if max(values) > 0 else 1
    rows = ""
    for label, v in zip(labels, values):
        pct = (v / maxv) * 100
        rows += f"""
        <div style="margin-bottom:8px;">
          <div style="font-size:13px;margin-bottom:4px;">{html.escape(label)} — {v}</div>
          <div style="background:#eee; width:{width_px}px; height:16px; border-radius:4px;">
            <div style="width:{pct}%; height:100%; background:#4CAF50; border-radius:4px;"></div>
          </div>
        </div>
        """
    return rows

def to_html_table(data, headers):
    """
    Convert list of dicts into HTML table.
    """
    html = "<table border='1' cellpadding='5'><tr>"
    for h in headers:
        html += f"<th>{h}</th>"
    html += "</tr>"

    for row in data:
        html += "<tr>"
        for h in headers:
            html += f"<td>{row.get(h, '')}</td>"
        html += "</tr>"
    html += "</table>"
    return html

def kpi_summary(entries):
    """
    Summarise KPI entries into text.
    """
    summary_lines = []
    for e in entries:
        summary_lines.append(
            f"{e['kpi_name']}: {e['value']} (Target: {e['target']})"
        )
    return "\n".join(summary_lines)