"""Excel and PDF exports.

Excel keeps the sheet readable (frozen header, sized columns, importance
colours). PDF is rendered by Qt's own text engine, which is what makes Arabic
come out shaped and right-to-left instead of as disconnected letters.
"""
import datetime
import html
import os

from PyQt5 import QtCore, QtGui

from . import theme
from .i18n import category_label, i18n, tr


def default_filename(username, extension):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d")
    base = "tasks_%s_%s" % (username.replace(" ", "-"), stamp)
    return "%s.%s" % (base, extension)


# --------------------------------------------------------------------------
# Excel
# --------------------------------------------------------------------------
def export_excel(path, tasks, theme_name="dark"):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    palette = theme.palette(theme_name)
    header_fill = PatternFill("solid", fgColor="0D1626")
    header_font = Font(color="F4F7FF", bold=True, size=11)
    thin = Side(style="thin", color="D6DEEC")
    border = Border(bottom=thin)
    importance_fills = {
        1: PatternFill("solid", fgColor="E8F8F1"),
        2: PatternFill("solid", fgColor="FEF6E4"),
        3: PatternFill("solid", fgColor="FDE9EE"),
    }

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = tr("col_task")
    headers = [tr("col_task"), tr("col_status"), tr("col_importance"),
               tr("col_category"), tr("col_reminders")]
    sheet.append(headers)
    for column, _ in enumerate(headers, start=1):
        cell = sheet.cell(row=1, column=column)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    sheet.row_dimensions[1].height = 24

    for index, task in enumerate(tasks, start=2):
        reminders = ", ".join(
            dt.strftime("%Y-%m-%d %H:%M") for dt in task.reminder_datetimes()
        )
        sheet.append([
            task.text,
            tr("status_done") if task.checked else tr("status_open"),
            tr("imp_%d" % task.importance),
            task.category,
            reminders,
        ])
        for column in range(1, len(headers) + 1):
            cell = sheet.cell(row=index, column=column)
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=column == 1)
        if task.checked:
            sheet.cell(row=index, column=1).font = Font(strike=True, color="6C7A94")
        if task.importance in importance_fills:
            sheet.cell(row=index, column=3).fill = importance_fills[task.importance]

    widths = (46, 12, 14, 18, 28)
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(headers)), max(1, len(tasks) + 1))
    workbook.save(path)
    return path


# --------------------------------------------------------------------------
# PDF
# --------------------------------------------------------------------------
def _pdf_parts(tasks, username, theme_name="dark"):
    """A print-friendly page: dark ink on white, whatever the app theme is."""
    ink = "#0B1630"
    mute = "#4A5878"
    dim = "#7E8BA6"
    done = sum(1 for t in tasks if t.checked)
    locale = QtCore.QLocale("ar" if i18n.is_rtl else "en")
    rows = []
    for task in tasks:
        color = dim if task.checked else ink
        strike = "text-decoration: line-through;" if task.checked else ""
        importance = tr("imp_%d" % task.importance)
        imp_color = theme.importance_color(task.importance, "light")
        reminders = ", ".join(dt.strftime("%Y-%m-%d %H:%M") for dt in task.reminder_datetimes())

        # the task cell carries the title, then its notes and steps in smaller type
        cell = ['<div style="color:%s;%s">%s</div>'
                % (color, strike, html.escape(task.text))]
        if task.notes:
            cell.append('<div style="color:%s; font-size:8.5pt; margin-top:2px">%s</div>'
                        % (mute, html.escape(task.notes)))
        steps_done, steps_total = task.sub_progress()
        if steps_total:
            cell.append('<div style="color:%s; font-size:8.5pt; margin-top:2px">%s</div>'
                        % (dim, html.escape(tr("col_steps", done=steps_done,
                                               total=steps_total))))

        due_day = task.due_date()
        if due_day is not None:
            due = locale.toString(QtCore.QDate(due_day.year, due_day.month, due_day.day),
                                  "d MMM yyyy")
        else:
            due = ""
        rows.append(
            '<tr>'
            '<td>%(cell)s</td>'
            '<td align="center" style="color:%(mute)s; font-size:9pt">%(status)s</td>'
            '<td style="color:%(mute)s; font-size:9pt">%(due)s</td>'
            '<td style="color:%(mute)s">%(category)s</td>'
            '<td align="center" style="color:%(imp_color)s">%(importance)s</td>'
            '<td style="color:%(mute)s; font-size:9pt">%(reminders)s</td>'
            '</tr>' % {
                "cell": "".join(cell),
                "mute": mute,
                "status": html.escape(tr("status_done") if task.checked
                                      else tr("status_open")),
                "due": html.escape(due),
                "category": html.escape(category_label(task.category)),
                "imp_color": imp_color,
                "importance": html.escape(importance),
                "reminders": html.escape(reminders),
            }
        )

    generated = locale.toString(QtCore.QDateTime.currentDateTime(), "d MMM yyyy, hh:mm")
    prefix = """
<html><head>%(style)s</head><body>
<h1>%(title)s</h1>
<div class="meta">%(for_user)s</div>
<div class="meta">%(summary)s</div>
<div class="meta">%(generated)s</div>
""" % {
        "style": _page_style(),
        "title": html.escape(tr("pdf_title")),
        "for_user": html.escape(tr("pdf_for", name=username)),
        "summary": html.escape(tr("progress", done=done, total=len(tasks))),
        "generated": html.escape(tr("pdf_generated", when=generated)),
    }
    head = ('<tr><th width="32%%">%s</th><th width="8%%">%s</th><th width="12%%">%s</th>'
            '<th width="14%%">%s</th><th width="12%%">%s</th><th width="22%%">%s</th></tr>'
            % (html.escape(tr("col_task")), html.escape(tr("col_status")),
               html.escape(tr("col_due")), html.escape(tr("col_category")),
               html.escape(tr("col_importance")), html.escape(tr("col_reminders"))))
    suffix = "</body></html>"
    return prefix, head, rows, suffix


def _pdf_html(tasks, username, theme_name="dark"):
    """Kept for callers that want the whole report as one string."""
    prefix, head, rows, suffix = _pdf_parts(tasks, username)
    return prefix + "<table>" + head + "".join(rows) + "</table>" + suffix


def _rtl_option():
    option = QtGui.QTextOption()
    option.setTextDirection(QtCore.Qt.RightToLeft)
    option.setAlignment(QtCore.Qt.AlignRight)
    return option


def _page_style():
    return """
body { color: #0B1630; font-family: '%s'; }
h1 { font-size: 20pt; margin: 0 0 4px 0; color: #0B1630; }
h2 { font-size: 11pt; margin: 18px 0 6px 0; color: #0B1630; }
.meta { color: #4A5878; font-size: 9pt; margin: 1px 0; }
.muted { color: #7E8BA6; font-size: 9pt; }
table { width: 100%%; border-collapse: collapse; margin-top: 10px; }
th { text-align: left; font-size: 8.5pt; color: #4A5878; padding: 6px 6px;
     border-bottom: 1.5px solid #0A6CFF; }
td { font-size: 9.5pt; padding: 7px 6px; border-bottom: 0.5px solid #E2E8F5;
     vertical-align: top; }
tr { page-break-inside: avoid; }
td.n { text-align: right; white-space: nowrap; }
""" % theme.font_family(i18n.language)


def _document(html_text, width, height):
    document = QtGui.QTextDocument()
    font = QtGui.QFont(theme.font_family(i18n.language))
    font.setPointSize(10)
    document.setDefaultFont(font)
    document.setDocumentMargin(0)
    if i18n.is_rtl:
        document.setDefaultTextOption(_rtl_option())
    document.setPageSize(QtCore.QSizeF(width, height))
    document.setHtml(html_text)
    return document


def _fits(html_text, width, height):
    return _document(html_text, width, height).size().height() <= height


def paginate(prefix, head, rows, suffix, width, height):
    """Split a long table into pages that each fit, so no row is cut in two."""
    if not rows:
        return [prefix + "<table>" + head + "</table>" + suffix]
    pages = []
    remaining = list(rows)
    first = True
    while remaining:
        opening = prefix if first else ""
        chunk = []
        # grow the chunk while the page still fits
        for row in remaining:
            trial = opening + "<table>" + head + "".join(chunk + [row]) + "</table>" + suffix
            if chunk and not _fits(trial, width, height):
                break
            chunk.append(row)
        if not chunk:                       # a single row taller than a page
            chunk = [remaining[0]]
        pages.append(opening + "<table>" + head + "".join(chunk) + "</table>" + suffix)
        remaining = remaining[len(chunk):]
        first = False
    return pages


def render_pdf(path, pages_html, footer_note=""):
    """Write one PDF page per piece of HTML, with a footer and a page number."""
    if isinstance(pages_html, str):
        pages_html = [pages_html]
    writer = QtGui.QPdfWriter(path)
    writer.setPageSize(QtGui.QPagedPaintDevice.A4)
    writer.setResolution(150)
    writer.setPageMargins(QtCore.QMarginsF(16, 14, 16, 14), QtGui.QPageLayout.Millimeter)

    page_width = float(writer.width())
    page_height = float(writer.height())
    footer_height = 34.0
    body_height = page_height - footer_height
    total = len(pages_html)

    footer_font = QtGui.QFont(theme.font_family(i18n.language))
    footer_font.setPointSize(8)
    painter = QtGui.QPainter()
    painter.begin(writer)
    for index, html_text in enumerate(pages_html):
        if index:
            writer.newPage()
        document = _document(html_text, page_width, body_height)
        document.drawContents(painter, QtCore.QRectF(0.0, 0.0, page_width, body_height))

        painter.setFont(footer_font)
        painter.setPen(QtGui.QColor("#7E8BA6"))
        footer_rect = QtCore.QRectF(0.0, body_height + 8.0, page_width, footer_height - 8.0)
        align = (QtCore.Qt.AlignLeft if i18n.is_rtl else QtCore.Qt.AlignRight)
        painter.drawText(footer_rect, QtCore.Qt.AlignVCenter | QtCore.Qt.AlignHCenter,
                         tr("pdf_page", index=index + 1, total=total))
        if footer_note:
            painter.drawText(footer_rect, QtCore.Qt.AlignVCenter | align, footer_note)
    painter.end()
    return path


def export_pdf(path, tasks, username, theme_name="dark"):
    prefix, head, rows, suffix = _pdf_parts(tasks, username)
    writer_width, writer_height = _page_size()
    pages = paginate(prefix, head, rows, suffix, writer_width, writer_height)
    return render_pdf(path, pages, footer_note=username)


def _page_size():
    writer = QtGui.QPdfWriter(QtCore.QBuffer())
    writer.setPageSize(QtGui.QPagedPaintDevice.A4)
    writer.setResolution(150)
    writer.setPageMargins(QtCore.QMarginsF(16, 14, 16, 14), QtGui.QPageLayout.Millimeter)
    return float(writer.width()), float(writer.height()) - 34.0


def toggl_pdf(path, report, start, end, project_names=None, username=""):
    """The Toggl page as a printable report."""
    locale = QtCore.QLocale("ar" if i18n.is_rtl else "en")
    generated = locale.toString(QtCore.QDateTime.currentDateTime(), "d MMM yyyy, hh:mm")

    def day_label(value):
        try:
            parsed = datetime.date.fromisoformat(str(value)[:10])
        except ValueError:
            return str(value)
        return locale.toString(QtCore.QDate(parsed.year, parsed.month, parsed.day),
                               "d MMM yyyy")

    def hours(seconds):
        from . import toggl_api
        return toggl_api.humanise(seconds)

    def table(title, pairs, empty_text):
        rows = []
        for name, seconds in pairs[:40]:
            rows.append('<tr><td>%s</td><td class="n">%s</td></tr>'
                        % (html.escape(str(name)), html.escape(hours(seconds))))
        body = "".join(rows) or '<tr><td colspan="2" class="muted">%s</td></tr>' \
            % html.escape(empty_text)
        return ('<h2>%s</h2><table><tr><th>%s</th><th class="n">%s</th></tr>%s</table>'
                % (html.escape(title), html.escape(tr("col_task")),
                   html.escape(tr("toggl_week")).replace(tr("toggl_week"), ""), body))

    top_project = report["top_project"][0] if report["top_project"] else None
    top_subject = report["top_task"][0] if report["top_task"] else None
    hour = report["busiest_hour"]
    share = int(round(report["weekend_seconds"] * 100.0 / report["total"])) \
        if report["total"] else 0

    insights = [
        (tr("toggl_busiest_day"), day_label(report["busiest_day"][0])
         if report["busiest_day"][0] else "-"),
        (tr("toggl_busiest_hour"), tr("toggl_at", hour=hour[0]) if hour else "-"),
        (tr("toggl_active_days"), str(report["active_days"])),
        (tr("toggl_avg_session"), hours(report["average_session"])),
        (tr("toggl_longest"), hours(report["longest_session"])),
        (tr("toggl_weekend"), "%d%%" % share),
    ]
    insight_rows = "".join(
        '<tr><td class="muted">%s</td><td class="n">%s</td></tr>'
        % (html.escape(name), html.escape(value)) for name, value in insights)

    body = """
<html><head>%(style)s</head><body>
<h1>%(title)s</h1>
<div class="meta">%(range)s</div>
<div class="meta">%(generated)s</div>
<h2>%(totals)s</h2>
<table>
<tr><th>%(today)s</th><th>%(week)s</th><th>%(in_range)s</th></tr>
<tr><td>%(today_v)s</td><td>%(week_v)s</td><td>%(range_v)s</td></tr>
</table>
<h2>%(leaders)s</h2>
<table>
<tr><th>%(top_project)s</th><th>%(top_subject)s</th></tr>
<tr><td>%(project_v)s</td><td>%(subject_v)s</td></tr>
</table>
<h2>%(insights)s</h2>
<table>%(insight_rows)s</table>
%(by_day)s
%(by_task)s
</body></html>
""" % {
        "style": _page_style(),
        "title": html.escape(tr("nav_toggl")),
        "range": html.escape(tr("toggl_range_line", start=day_label(start),
                                end=day_label(end))),
        "generated": html.escape(tr("pdf_generated", when=generated)),
        "totals": html.escape(tr("toggl_insights")),
        "today": html.escape(tr("nav_today")),
        "week": html.escape(tr("toggl_week")),
        "in_range": html.escape(tr("toggl_in_range")),
        "today_v": html.escape(hours(report["today"])),
        "week_v": html.escape(hours(report["week"])),
        "range_v": html.escape(hours(report["total"])),
        "leaders": html.escape(tr("toggl_top_project") + " · " + tr("toggl_top_subject")),
        "top_project": html.escape(tr("toggl_top_project")),
        "top_subject": html.escape(tr("toggl_top_subject")),
        "project_v": html.escape(top_project[0] + " — " + hours(top_project[1]))
        if top_project else html.escape(tr("toggl_no_project")),
        "subject_v": html.escape((top_subject[0] or tr("toggl_no_description"))
                                 + " — " + hours(top_subject[1]))
        if top_subject else html.escape(tr("toggl_no_subject")),
        "insights": html.escape(tr("toggl_insights")),
        "insight_rows": insight_rows,
        "by_day": table(tr("toggl_by_day"),
                        [(day_label(day), seconds) for day, seconds in report["by_day"]],
                        tr("toggl_empty")),
        "by_task": table(tr("toggl_by_task"),
                         [(name or tr("toggl_no_description"), seconds)
                          for name, seconds in report["by_task"]], tr("toggl_empty")),
    }
    return render_pdf(path, body, footer_note=username)
