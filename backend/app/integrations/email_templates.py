"""One professional look for every email Mogo sends.

Email programs (Gmail, Outlook, phones) ignore most modern CSS, so the HTML uses the classic safe
approach: tables for layout, inline styles, a "bulletproof" button (a coloured table cell, so it shows
even when images are off), and a plain-text version of the same message for spam filters and
text-only readers. Every value is HTML-escaped.
"""

from dataclasses import dataclass, field
from html import escape

BRAND = "#0f172a"   # deep navy: header and button
ACCENT = "#10b981"  # Mogo green: the logo dot and the top bar
BUTTON = "#047857"  # deeper green for buttons: stands out in light and dark mode, white text stays readable
TEXT = "#1f2937"
MUTED = "#6b7280"
BORDER = "#e5e7eb"


@dataclass
class Email:
    subject: str
    title: str
    preheader: str  # the grey preview line inboxes show next to the subject
    paragraphs: list[str]
    details: list[tuple[str, str]] = field(default_factory=list)  # label/value rows in a box
    button: tuple[str, str] | None = None  # (label, url)
    note: str = ""  # small print under the button (expiry, "if it wasn't you"…)
    footer: str = "You're receiving this because of activity on your Mogo account."


def render(email: Email) -> tuple[str, str]:
    """Returns (plain_text, html)."""
    return _text(email), _html(email)


def _text(e: Email) -> str:
    lines = [e.title, "", *[p for para in e.paragraphs for p in (para, "")]]
    if e.details:
        width = max(len(label) for label, _ in e.details)
        lines += [f"{label.ljust(width)}  {value}" for label, value in e.details] + [""]
    if e.button:
        label, url = e.button
        lines += [f"{label}:", url, ""]
    if e.note:
        lines += [e.note, ""]
    lines += ["—", "Mogo · Your company's private AI knowledge assistant", e.footer]
    return "\n".join(lines)


def _html(e: Email) -> str:
    paragraphs = "".join(
        f'<p style="margin:0 0 16px;font-size:15px;line-height:24px;color:{TEXT};">{escape(p)}</p>'
        for p in e.paragraphs
    )
    details = ""
    if e.details:
        rows = "".join(
            f'<tr><td style="padding:8px 12px;font-size:13px;color:{MUTED};border-bottom:1px solid {BORDER};'
            f'white-space:nowrap;">{escape(label)}</td>'
            f'<td style="padding:8px 12px;font-size:14px;color:{TEXT};font-weight:600;'
            f'border-bottom:1px solid {BORDER};">{escape(value)}</td></tr>'
            for label, value in e.details
        )
        details = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
                   f'style="border:1px solid {BORDER};border-radius:8px;border-collapse:separate;'
                   f'margin:4px 0 24px;">{rows}</table>')
    button = ""
    if e.button:
        label, url = escape(e.button[0]), escape(e.button[1], quote=True)
        button = (
            f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 20px;"><tr>'
            f'<td align="center" bgcolor="{BUTTON}" style="border-radius:8px;border:1px solid {BUTTON};">'
            f'<a href="{url}" target="_blank" style="display:inline-block;padding:14px 28px;font-size:15px;'
            f'font-weight:700;color:#ffffff;text-decoration:none;border-radius:8px;background:{BUTTON};">{label}</a>'
            f'</td></tr></table>'
            f'<p style="margin:0 0 20px;font-size:12px;line-height:18px;color:{MUTED};">'
            f'Button not working? Copy this link into your browser:<br>'
            f'<a href="{url}" style="color:{BRAND};word-break:break-all;">{url}</a></p>'
        )
    note = (f'<p style="margin:0;font-size:13px;line-height:20px;color:{MUTED};">{escape(e.note)}</p>'
            if e.note else "")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(e.subject)}</title></head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{escape(e.preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:32px 12px;">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid {BORDER};">
<tr><td style="height:4px;background:{ACCENT};font-size:0;line-height:0;">&nbsp;</td></tr>
<tr><td style="padding:24px 32px;background:{BRAND};">
<span style="font-size:22px;font-weight:800;letter-spacing:-0.5px;color:#ffffff;">mogo</span><span style="color:{ACCENT};font-size:22px;font-weight:800;">&#9679;</span>
<div style="font-size:12px;color:#94a3b8;margin-top:2px;">Private AI knowledge assistant</div>
</td></tr>
<tr><td style="padding:32px;">
<h1 style="margin:0 0 20px;font-size:22px;line-height:30px;color:{BRAND};font-weight:700;">{escape(e.title)}</h1>
{paragraphs}{details}{button}{note}
</td></tr>
<tr><td style="padding:20px 32px;background:#f9fafb;border-top:1px solid {BORDER};">
<p style="margin:0;font-size:12px;line-height:18px;color:{MUTED};">{escape(e.footer)}<br>Mogo · Your company's private AI knowledge assistant</p>
</td></tr>
</table>
</td></tr></table>
</body></html>"""
