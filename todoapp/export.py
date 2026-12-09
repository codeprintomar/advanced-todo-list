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
def _pdf_html(tasks, username, theme_name):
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
    return """
<html><head><style>
body { color: %(ink)s; font-family: '%(font)s'; }
h1 { font-size: 21pt; margin: 0 0 6px 0; color: %(ink)s; }
.meta { color: %(mute)s; font-size: 9.5pt; margin: 1px 0; }
.bar { background: %(blue)s; height: 3px; }
table { width: 100%%; border-collapse: collapse; margin-top: 16px; }
th { text-align: left; font-size: 8.5pt; color: %(mute)s; padding: 7px 6px;
     border-bottom: 1.5px solid %(blue)s; }
td { font-size: 10pt; padding: 8px 6px; border-bottom: 0.5px solid %(line)s; }
</style></head><body>
<h1>%(title)s</h1>
<div class="meta">%(for_user)s</div>
<div class="meta">%(summary)s</div>
<div class="meta">%(generated)s</div>
<table>
<tr><th>%(col_task)s</th><th>%(col_status)s</th><th>%(col_due)s</th>
<th>%(col_category)s</th><th>%(col_importance)s</th><th>%(col_reminders)s</th></tr>
%(rows)s
</table>
</body></html>
""" % {
        "ink": ink,
        "mute": mute,
        "blue": "#0A6CFF",
        "line": "#E2E8F5",
        "font": theme.font_family(i18n.language),
        "title": html.escape(tr("pdf_title")),
        "for_user": html.escape(tr("pdf_for", name=username)),
        "summary": html.escape(tr("progress", done=done, total=len(tasks))),
        "generated": html.escape(tr("pdf_generated", when=generated)),
        "col_task": html.escape(tr("col_task")),
        "col_status": html.escape(tr("col_status")),
        "col_due": html.escape(tr("col_due")),
        "col_importance": html.escape(tr("col_importance")),
        "col_category": html.escape(tr("col_category")),
        "col_reminders": html.escape(tr("col_reminders")),
        "rows": "".join(rows) or '<tr><td colspan="6">-</td></tr>',
    }


def export_pdf(path, tasks, username, theme_name="dark"):
    writer = QtGui.QPdfWriter(path)
    writer.setPageSize(QtGui.QPagedPaintDevice.A4)
    writer.setResolution(150)
    writer.setPageMargins(QtCore.QMarginsF(18, 18, 18, 18), QtGui.QPageLayout.Millimeter)

    document = QtGui.QTextDocument()
    font = QtGui.QFont(theme.font_family(i18n.language))
    font.setPointSize(10)
    document.setDefaultFont(font)
    if i18n.is_rtl:
        document.setDefaultTextOption(_rtl_option())
    document.setHtml(_pdf_html(tasks, username, theme_name))
    document.setPageSize(QtCore.QSizeF(writer.width(), writer.height()))
    document.print_(writer)
    return path


def _rtl_option():
    option = QtGui.QTextOption()
    option.setTextDirection(QtCore.Qt.RightToLeft)
    option.setAlignment(QtCore.Qt.AlignRight)
    return option
