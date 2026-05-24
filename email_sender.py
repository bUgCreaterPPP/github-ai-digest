import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime


def send_digest(markdown_body: str) -> None:
    """Send the daily digest via QQ SMTP."""
    qq_email = os.getenv("QQ_EMAIL")
    auth_code = os.getenv("QQ_SMTP_AUTH_CODE")
    to_email_raw = os.getenv("TO_EMAIL", qq_email)
    recipients = [e.strip() for e in to_email_raw.split(",") if e.strip()]

    if not qq_email or not auth_code:
        raise RuntimeError("QQ_EMAIL and QQ_SMTP_AUTH_CODE must be set")

    today = datetime.now().strftime("%Y-%m-%d")

    msg = MIMEMultipart("alternative")
    msg["From"] = qq_email
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = f"GitHub AI 每日速报 — {today}"

    # Convert basic markdown to simple HTML for email
    html_body = _markdown_to_html(markdown_body)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=30) as server:
        server.login(qq_email, auth_code)
        server.sendmail(qq_email, recipients, msg.as_string())


def _markdown_to_html(md: str) -> str:
    """Minimal markdown-to-HTML for email rendering."""
    import re

    lines = md.split("\n")
    html_lines = []
    in_paragraph = False

    for line in lines:
        stripped = line.strip()

        if not stripped:
            if in_paragraph:
                html_lines.append("</p>")
                in_paragraph = False
            continue

        # Headers
        if stripped.startswith("### "):
            if in_paragraph:
                html_lines.append("</p>")
                in_paragraph = False
            text = stripped[4:]
            text = _inline_md(text)
            html_lines.append(f'<h3 style="color:#1a73e8;">{text}</h3>')
            continue
        if stripped.startswith("# "):
            if in_paragraph:
                html_lines.append("</p>")
                in_paragraph = False
            text = stripped[2:]
            text = _inline_md(text)
            html_lines.append(f'<h1 style="color:#202124;">{text}</h1>')
            continue

        # Horizontal rule
        if stripped == "---":
            if in_paragraph:
                html_lines.append("</p>")
                in_paragraph = False
            html_lines.append("<hr>")
            continue

        # Regular paragraph text
        if not in_paragraph:
            html_lines.append('<p style="color:#333;line-height:1.6;">')
            in_paragraph = True
        else:
            html_lines.append("<br>")
        html_lines.append(_inline_md(stripped))

    if in_paragraph:
        html_lines.append("</p>")

    body = "".join(html_lines)
    return f"""<html>
<head><meta charset="utf-8"></head>
<body style="max-width:680px;margin:0 auto;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;padding:20px;">
{body}
</body>
</html>"""


def _inline_md(text: str) -> str:
    """Convert inline markdown to HTML."""
    import re
    # Bold
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    # Links
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2" style="color:#1a73e8;">\1</a>', text)
    # Inline code
    text = re.sub(r"`(.+?)`", r'<code style="background:#f1f3f4;padding:1px 4px;border-radius:3px;">\1</code>', text)
    return text
