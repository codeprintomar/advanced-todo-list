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
def _rtl_option():
    option = QtGui.QTextOption()
    option.setTextDirection(QtCore.Qt.RightToLeft)
    option.setAlignment(QtCore.Qt.AlignRight)
    return option


def _page_style():
    """One place for the report's look: ink on white, whatever the app theme is."""
    align = "right" if i18n.is_rtl else "left"
    return """
body { color: #0B1630; font-family: '%(font)s'; }
p { margin: 0; }
.brand { color: #0A6CFF; font-size: 7.5pt; font-weight: 700; letter-spacing: 1.4px; }
h1 { font-size: 21pt; font-weight: 700; margin: 2px 0 2px 0; color: #0B1630; }
.meta { color: #4A5878; font-size: 9pt; margin: 1px 0; }
h2 { font-size: 12pt; font-weight: 700; color: #0B1630; margin: 16px 0 0 0; }
.count { color: #7E8BA6; font-size: 9pt; font-weight: 600; }
.rule { background-color: #0A6CFF; height: 2px; margin: 10px 0 2px 0; }
.thin { background-color: #E2E8F5; height: 1px; margin: 6px 0 8px 0; }
table { border-collapse: collapse; }
table.stats { margin: 10px 0 2px 0; }
table.stats td { padding: 0 26px 0 0; }
.n { font-size: 17pt; font-weight: 700; color: #0B1630; }
.l { font-size: 8pt; color: #7E8BA6; }
table.task { width: 100%%; border: 1px solid #E2E8F5; margin: 5px 0; }
table.task td { padding: 7px 10px; vertical-align: top; }
td.mark { width: 18px; }
.dot { background-color: #1E90FF; }
.dot-empty { background-color: #E2E8F5; }
.tick { color: #FFFFFF; font-size: 8pt; }
.title { font-size: 10.5pt; font-weight: 700; color: #0B1630; }
.title.done { color: #7E8BA6; text-decoration: line-through; font-weight: 600; }
.line { font-size: 8.5pt; color: #4A5878; margin-top: 2px; }
.notes { font-size: 8.5pt; color: #7E8BA6; margin-top: 3px; }
.high { color: #D6336C; }
.medium { color: #B5761B; }
.low { color: #1E8E63; }
.none { color: #7E8BA6; }
.late { color: #D6336C; }
td.right { text-align: right; }
""" % {"font": theme.font_family(i18n.language), "align": align}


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


def paginate_blocks(prefix, blocks, suffix, width, height):
    """Fill pages block by block, so a task card never splits across a page."""
    if not blocks:
        return [prefix + suffix]
    pages = []
    remaining = list(blocks)
    first = True
    carried = ""          # the section a page continues from
    while remaining:
        opening = prefix if first else ""
        chunk = []
        for block in remaining:
            trial = opening + "".join(chunk + [block["html"]]) + suffix
            if chunk and not _fits(trial, width, height):
                break
            chunk.append(block["html"])
        if not chunk:
            chunk = [remaining[0]["html"]]
        # never leave a section heading alone at the foot of a page
        if len(chunk) > 1 and remaining[len(chunk) - 1].get("heading") \
                and len(remaining) > len(chunk):
            chunk = chunk[:-1]
        taken = remaining[:len(chunk)]
        lead = ""
        if carried and taken and taken[0].get("section") == carried:
            lead = ('<div style="font-size:9pt;font-weight:700;color:#7E8BA6;'
                    'margin-bottom:4px">%s</div>' % carried)
        pages.append(opening + lead + "".join(chunk) + suffix)
        carried = taken[-1].get("section", "") if taken else carried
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
    writer.setPageMargins(QtCore.QMarginsF(18, 16, 18, 16), QtGui.QPageLayout.Millimeter)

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
        footer_rect = QtCore.QRectF(0.0, body_height + 10.0, page_width, footer_height - 10.0)
        align = (QtCore.Qt.AlignLeft if i18n.is_rtl else QtCore.Qt.AlignRight)
        painter.drawText(footer_rect, QtCore.Qt.AlignVCenter | QtCore.Qt.AlignHCenter,
                         tr("pdf_page", index=index + 1, total=total))
        if footer_note:
            painter.drawText(footer_rect, QtCore.Qt.AlignVCenter | align, footer_note)
    painter.end()
    return path


def _page_size():
    writer = QtGui.QPdfWriter(QtCore.QBuffer())
    writer.setPageSize(QtGui.QPagedPaintDevice.A4)
    writer.setResolution(150)
    writer.setPageMargins(QtCore.QMarginsF(18, 16, 18, 16), QtGui.QPageLayout.Millimeter)
    return float(writer.width()), float(writer.height()) - 34.0


def _importance_class(level):
    return {1: "low", 2: "medium", 3: "high"}.get(int(level or 0), "none")


def _dot(checked):
    """A small square marker, drawn with a table cell since Qt cannot round corners."""
    colour = "#1E90FF" if checked else "#DCE4F2"
    return ('<table cellspacing="0" cellpadding="0"><tr>'
            '<td width="11" height="11" bgcolor="%s"></td></tr></table>' % colour)


def _task_block(task, locale, today):
    align = ' align="right"' if i18n.is_rtl else ""
    steps_done, steps_total = task.sub_progress()
    due_day = task.due_date()

    if due_day is None:
        due_text = tr("pdf_no_date")
        due_colour = "#7E8BA6"
    else:
        due_text = "%s %s" % (tr("pdf_due"),
                              locale.toString(QtCore.QDate(due_day.year, due_day.month,
                                                           due_day.day), "d MMM yyyy"))
        late = (due_day < today) and not task.checked
        due_colour = "#D6336C" if late else "#4A5878"

    bits = ['<span style="color:%s">%s</span>' % (due_colour, html.escape(due_text))]
    if task.importance:
        colour = {"1": "#1E8E63", "2": "#B5761B", "3": "#D6336C"}.get(
            str(task.importance), "#7E8BA6")
        bits.append('<span style="color:%s">%s</span>'
                    % (colour, html.escape(tr("imp_%d" % task.importance))))
    if steps_total:
        bits.append('<span style="color:#7E8BA6">%s</span>'
                    % html.escape(tr("col_steps", done=steps_done, total=steps_total)))
    reminders = task.reminder_datetimes()
    if reminders:
        bits.append('<span style="color:#7E8BA6">%s %s</span>'
                    % (html.escape(tr("pdf_reminder")),
                       html.escape(reminders[0].strftime("%d %b %H:%M"))))

    title_style = ("font-size:10.5pt;font-weight:700;color:#7E8BA6;"
                   "text-decoration:line-through" if task.checked else
                   "font-size:10.5pt;font-weight:700;color:#0B1630")
    body = ['<div style="%s">%s</div>' % (title_style, html.escape(task.text)),
            '<div style="font-size:8.5pt;color:#4A5878;margin-top:2px">%s</div>'
            % " &nbsp;&middot;&nbsp; ".join(bits)]
    if task.notes:
        body.append('<div style="font-size:8.5pt;color:#7E8BA6;margin-top:3px">%s</div>'
                    % html.escape(task.notes))
    mark = '<td width="20" valign="top">%s</td>' % _dot(task.checked)
    text = '<td%s>%s</td>' % (align, "".join(body))
    cells = (text + mark) if i18n.is_rtl else (mark + text)
    return ('<table width="100%%" cellspacing="0" cellpadding="0"><tr>%s</tr></table>'
            % cells)


def _bar(colour="#E9EEF7", height=1):
    """A hairline rule. The filler character keeps the line height down to 1px."""
    return ('<div style="background-color:%s; height:%dpx; font-size:1px">'
            '&nbsp;</div>' % (colour, height))


def _pdf_report(tasks, username):
    """The report as a header plus a list of blocks, ready to be paged."""
    locale = QtCore.QLocale("ar" if i18n.is_rtl else "en")
    today = datetime.date.today()
    done = sum(1 for t in tasks if t.checked)
    open_count = len(tasks) - done
    overdue = sum(1 for t in tasks
                  if not t.checked and t.due_date() is not None and t.due_date() < today)
    generated = locale.toString(QtCore.QDateTime.currentDateTime(), "d MMM yyyy, HH:mm")

    def stat(value, label):
        return ('<td style="padding-right:30px"><div style="font-size:17pt;'
                'font-weight:700;color:#0B1630">%d</div>'
                '<div style="font-size:8pt;color:#7E8BA6">%s</div></td>'
                % (value, html.escape(label)))

    prefix = """
<html><body>
<div style="font-size:7.5pt;font-weight:700;color:#0A6CFF;letter-spacing:1.4px">%(brand)s</div>
<div style="font-size:21pt;font-weight:700;color:#0B1630;margin-top:2px">%(title)s</div>
<div style="font-size:9pt;color:#4A5878;margin-top:2px">%(for_user)s</div>
<div style="font-size:9pt;color:#4A5878">%(generated)s</div>
<table cellspacing="0" cellpadding="0" style="margin-top:10px"><tr>%(stats)s</tr></table>
<div style="height:10px"></div>
%(bar)s
<div style="height:4px"></div>
""" % {
        "brand": html.escape(tr("app_name").upper()),
        "title": html.escape(tr("pdf_title")),
        "for_user": html.escape(tr("pdf_for", name=username)),
        "generated": html.escape(tr("pdf_generated", when=generated)),
        "bar": _bar("#0A6CFF", 2),
        "stats": (stat(len(tasks), tr("col_task")) + stat(done, tr("status_done"))
                  + stat(open_count, tr("status_open")) + stat(overdue, tr("pdf_overdue"))),
    }
    suffix = "</body></html>"

    groups = {}
    for task in tasks:
        groups.setdefault(task.category, []).append(task)
    order = sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0].lower()))

    blocks = []
    for category, items in order:
        items.sort(key=lambda t: (t.checked,
                                  t.due_date() or datetime.date.max,
                                  -t.importance,
                                  t.created_at or ""))
        title = html.escape(category_label(category))
        blocks.append({
            "section": title,
            "heading": True,
            "html": ('<div class="heading" style="margin-top:18px">'
                     '<div style="font-size:12pt;font-weight:700;color:#0B1630">%s '
                     '<span style="font-size:9pt;font-weight:600;color:#7E8BA6">(%d)</span>'
                     '</div><div style="height:4px"></div>%s'
                     '<div style="height:6px"></div></div>'
                     % (title, len(items), _bar("#DCE4F2", 1))),
        })
        for index, task in enumerate(items):
            blocks.append({"section": title, "heading": False,
                           "html": '<div style="margin-top:2px">%s</div>'
                                   % _task_block(task, locale, today)})
            if index < len(items) - 1:
                blocks.append({"section": title, "heading": False,
                               "html": '<div style="height:6px"></div>'
                                       + _bar("#F1F4FA", 1)})
    return prefix, blocks, suffix


def _pdf_parts(tasks, username, theme_name="dark"):
    prefix, blocks, suffix = _pdf_report(tasks, username)
    return prefix, "", [b["html"] for b in blocks], suffix


def _pdf_html(tasks, username, theme_name="dark"):
    prefix, blocks, suffix = _pdf_report(tasks, username)
    return prefix + "".join(b["html"] for b in blocks) + suffix


def export_pdf(path, tasks, username, theme_name="dark"):
    prefix, blocks, suffix = _pdf_report(tasks, username)
    width, height = _page_size()
    pages = paginate_blocks(prefix, blocks, suffix, width, height)
    return render_pdf(path, pages, footer_note=username)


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
