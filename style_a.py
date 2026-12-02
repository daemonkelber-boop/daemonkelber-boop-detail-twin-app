"""Style A – Dark Engineering, applied to Streamlit.

Token values are copied from the Design System artifact 'Style A – Dark Engineering'
(project/tokens.json). Dark is the default mode; light is that system's derived mode.
App code reads colours through css variables (--ds-*), never a hex of its own.
"""
from __future__ import annotations

import html

import streamlit as st

TOKENS = {
    "dark": {
        "bg-page": "#131b2a", "bg-surface": "#1e293b", "bg-surface-alt": "#172131", "bg-hover": "#273449",
        "bg-nav": "#ffffff", "nav-border": "#e5e7eb", "nav-brand": "#111827", "nav-text": "#6b7280",
        "nav-text-active": "#111827", "nav-indicator": "#1e40af", "divider": "#0f172a", "border": "#2c394b",
        "border-strong": "#475569", "input-bg": "#0f172a", "text-primary": "#f1f5f9",
        "text-secondary": "#cbd5e1", "text-muted": "#8e9cb2", "thead-text": "#e2e8f0", "primary": "#065f46",
        "primary-hover": "#047857", "on-primary": "#ffffff", "secondary": "#334155",
        "secondary-hover": "#475569", "on-secondary": "#dbe7f9", "link": "#93c5fd", "success": "#4ade80",
        "warning": "#fbbf24", "danger": "#f87171", "info": "#60a5fa", "success-bg": "#123a2b",
        "success-text": "#4ade80", "warning-bg": "#3b2f12", "warning-text": "#fbbf24", "danger-bg": "#3f1d24",
        "danger-text": "#fca5a5", "info-bg": "#172f4f", "info-text": "#93c5fd", "track": "#334155",
    },
    "light": {
        "bg-page": "#f1f5f9", "bg-surface": "#ffffff", "bg-surface-alt": "#f8fafc", "bg-hover": "#eef2f7",
        "bg-nav": "#ffffff", "nav-border": "#e2e8f0", "nav-brand": "#111827", "nav-text": "#6b7280",
        "nav-text-active": "#111827", "nav-indicator": "#1e40af", "divider": "#e2e8f0", "border": "#e2e8f0",
        "border-strong": "#8492a6", "input-bg": "#ffffff", "text-primary": "#0f172a",
        "text-secondary": "#334155", "text-muted": "#5b6a7e", "thead-text": "#1e293b", "primary": "#065f46",
        "primary-hover": "#047857", "on-primary": "#ffffff", "secondary": "#e2e8f0",
        "secondary-hover": "#cbd5e1", "on-secondary": "#1e293b", "link": "#1d4ed8", "success": "#16a34a",
        "warning": "#d97706", "danger": "#dc2626", "info": "#2563eb", "success-bg": "#dcfce7",
        "success-text": "#166534", "warning-bg": "#fef3c7", "warning-text": "#92400e", "danger-bg": "#fee2e2",
        "danger-text": "#b91c1c", "info-bg": "#dbeafe", "info-text": "#1e40af", "track": "#e2e8f0",
    },
}


def mode() -> str:
    """'dark' or 'light' from the configured theme (.streamlit/config.toml).
    st.context.theme.type is not used: it reports the OS colour scheme, not the
    app's active custom theme, so cards would come out light on a dark page."""
    try:
        t = st.get_option("theme.base")
        return t if t in TOKENS else "dark"
    except Exception:
        return "dark"


def css_vars(m: str | None = None) -> str:
    t = TOKENS[m or mode()]
    return ";".join(f"--ds-{k}:{v}" for k, v in t.items())


def apply() -> None:
    st.markdown(f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700&family=Roboto+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {{ {css_vars()} }}
html, body, .stApp {{ font-family: "Nunito", "Segoe UI", system-ui, sans-serif; }}
[data-testid="stIconMaterial"], [class*="material-symbols"] {{ font-family: "Material Symbols Rounded" !important; }}
code, .mono {{ font-family: "Roboto Mono", ui-monospace, Consolas, monospace; }}
header[data-testid="stHeader"] {{ background: var(--ds-bg-nav); border-bottom: 1px solid var(--ds-nav-border); }}
header[data-testid="stHeader"] * {{ color: var(--ds-nav-text); }}
.block-container {{ padding-top: 4.2rem; max-width: 1500px; }}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{
  text-transform: uppercase; letter-spacing: .08em; font-weight: 700; font-size: 12px; border-radius: 4px; }}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {{
  background: var(--ds-primary); color: var(--ds-on-primary); border-color: var(--ds-primary); }}
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primaryFormSubmit"]:hover {{
  background: var(--ds-primary-hover); border-color: var(--ds-primary-hover); }}
.stButton button[kind="secondary"], .stDownloadButton button {{
  background: var(--ds-secondary); color: var(--ds-on-secondary); border-color: var(--ds-secondary); }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 12px; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: var(--ds-text-primary); font-weight: 700; }}
div[data-baseweb="tab-highlight"] {{ background-color: var(--ds-success); }}
.ds-head {{ background: var(--ds-bg-surface); border: 1px solid var(--ds-border); border-radius: 12px;
  padding: 16px 20px; margin-bottom: 16px; display: flex; gap: 16px; align-items: flex-end; }}
.ds-eyebrow {{ color: var(--ds-text-muted); font-size: 11px; font-weight: 700; letter-spacing: .12em;
  text-transform: uppercase; margin-bottom: 4px; }}
.ds-title {{ color: var(--ds-text-primary); font-size: 24px; font-weight: 600; line-height: 1.2; margin: 0; }}
.ds-sub {{ color: var(--ds-text-muted); font-size: 13px; margin-top: 4px; }}
.ds-stats {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin: 4px 0 16px; }}
.ds-stat {{ background: var(--ds-bg-surface); border: 1px solid var(--ds-border); border-radius: 12px; padding: 14px 18px; }}
.ds-stat .k {{ color: var(--ds-text-muted); font-size: 12px; font-weight: 700; }}
.ds-stat .v {{ color: var(--ds-text-primary); font-size: 30px; font-weight: 700; line-height: 1.1;
  font-variant-numeric: tabular-nums; }}
.ds-stat .v.ok {{ color: var(--ds-success); }} .ds-stat .v.bad {{ color: var(--ds-danger); }}
.ds-badge {{ display: inline-block; border-radius: 999px; padding: 2px 10px; font-size: 12px; font-weight: 700; }}
.ds-badge.ok {{ background: var(--ds-success-bg); color: var(--ds-success-text); }}
.ds-badge.bad {{ background: var(--ds-danger-bg); color: var(--ds-danger-text); }}
.ds-badge.info {{ background: var(--ds-info-bg); color: var(--ds-info-text); }}
.ds-checks {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
.ds-checks th {{ text-align: left; color: var(--ds-thead-text); font-size: 12px; font-weight: 700;
  padding: 10px 12px; border-bottom: 1px solid var(--ds-divider); }}
.ds-checks td {{ padding: 14px 12px; border-bottom: 1px solid var(--ds-divider); color: var(--ds-text-primary);
  vertical-align: top; }}
.ds-checks td.m {{ font-family: "Roboto Mono", monospace; font-size: 12.5px; color: var(--ds-text-secondary); }}
.ds-checks td.n {{ color: var(--ds-text-muted); font-size: 12px; }}
@media (max-width: 800px) {{ .ds-stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
</style>""", unsafe_allow_html=True)


def header(eyebrow: str, title: str, sub: str = "") -> None:
    st.markdown(f'<div class="ds-head"><div><div class="ds-eyebrow">{html.escape(eyebrow)}</div>'
                f'<div class="ds-title">{html.escape(title)}</div>'
                + (f'<div class="ds-sub">{html.escape(sub)}</div>' if sub else "") + "</div></div>",
                unsafe_allow_html=True)


def stats(items: list[tuple[str, str, str]]) -> None:
    """[(label, value, '' | 'ok' | 'bad')]"""
    cells = "".join(f'<div class="ds-stat"><div class="k">{html.escape(k)}</div>'
                    f'<div class="v {c}">{html.escape(v)}</div></div>' for k, v, c in items)
    st.markdown(f'<div class="ds-stats">{cells}</div>', unsafe_allow_html=True)


def checks_table(checks: list[dict]) -> None:
    rows = "".join(
        f'<tr><td><span class="ds-badge {"ok" if c["ok"] else "bad"}">{"✓ Pass" if c["ok"] else "✗ Fail"}</span></td>'
        f'<td>{html.escape(c["what"])}</td><td class="m">{html.escape(str(c["model"]))}</td>'
        f'<td class="m">{html.escape(str(c["ref"]))}</td><td class="n">{html.escape(c.get("note") or "")}</td></tr>'
        for c in checks)
    st.markdown(f'<table class="ds-checks"><thead><tr><th>Result</th><th>Check</th><th>Measured</th>'
                f'<th>Held against</th><th>Note</th></tr></thead><tbody>{rows}</tbody></table>',
                unsafe_allow_html=True)


def viewer_css(m: str | None = None) -> str:
    """Override the detail-twin viewer's own colour variables with Style A tokens."""
    t = TOKENS[m or mode()]
    dark = (m or mode()) == "dark"
    return (f":root,:root[data-theme]{{--bg:{t['bg-page']};--panel:{t['bg-surface']};--panel2:{t['bg-surface-alt']};"
            f"--line:{t['border']};--fg:{t['text-primary']};--muted:{t['text-muted']};--accent:{t['primary']};"
            f"--accent-fg:{t['on-primary']};--ok:{t['success']};--bad:{t['danger']};--hl:{t['warning']};"
            + ("--vp1:#273449;--vp2:#131b2a;--edge:#040608;--grid:#5b6775;--dim:#93c5fd;--label:rgba(19,27,42,.88);"
               if dark else
               "--vp1:#f8fafc;--vp2:#e2e8f0;--edge:#10151b;--grid:#8c98a6;--dim:#1e40af;--label:rgba(255,255,255,.9);")
            + "--sans:'Nunito','Segoe UI',system-ui,sans-serif;--mono:'Roboto Mono',ui-monospace,Consolas,monospace}")
