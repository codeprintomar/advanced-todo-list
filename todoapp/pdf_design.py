"""The printed report, drawn rather than marked up.

Qt's rich text engine cannot do rounded corners, columns or real graphics, so
the report is painted: every page is laid out in points on an A4 sheet, which
gives exact control over spacing, rules, bars and the cover. Text goes through
QPainter.drawText with word wrap, which shapes Arabic and keeps a right-to-left
line correctly ordered.

Three designs live here:

  cards      a navy cover, then one card per task with a coloured spine
  editorial  a masthead and two columns of numbered entries, quiet enough to
             photocopy; the only colour is one ink rule
  dashboard  a dark header band with count tiles, then striped rows

All three flip for Arabic and stay legible in greyscale.
"""
import datetime

from PyQt5 import QtCore, QtGui

from . import theme
from .i18n import i18n, tr

A4 = QtCore.QSizeF(595.28, 841.89)      # points
MARGIN = 48.0
FOOTER = 40.0
GUTTER = 26.0

INK = QtGui.QColor("#0B1630")
MUTE = QtGui.QColor("#4A5878")
DIM = QtGui.QColor("#8A97AE")
LINE = QtGui.QColor("#E1E7F3")
SOFT = QtGui.QColor("#F4F7FC")
BLUE = QtGui.QColor("#0A6CFF")
NAVY = QtGui.QColor("#050913")
PAPER = QtGui.QColor("#FFFFFF")
LATE = QtGui.QColor("#D6336C")
TEAL = QtGui.QColor("#12A594")

PRIORITY = {
    1: QtGui.QColor("#1E8E63"),
    2: QtGui.QColor("#B5761B"),
    3: QtGui.QColor("#D6336C"),
}
CATEGORY_COLOURS = [QtGui.QColor(c) for c in ("#0A6CFF", "#7C5CFF", "#12A594",
                                              "#E8590C", "#D6336C", "#2F9E44")]

# Qt mirrors AlignLeft/AlignRight against the painter's layout direction, so
# with the direction set for the language these mean "start" and "end" of a line
# whatever the script: START puts Arabic at the right edge, END at the left.
ALIGN_LEFT = QtCore.Qt.AlignLeft | QtCore.Qt.TextWordWrap
ALIGN_RIGHT = QtCore.Qt.AlignRight | QtCore.Qt.TextWordWrap
START = ALIGN_LEFT
END = ALIGN_RIGHT

ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


# --------------------------------------------------------------------------
# text
# --------------------------------------------------------------------------
def _font(size, bold=False, spacing=0.0, strike=False, family=None):
    font = QtGui.QFont(family or theme.font_family(i18n.language))
    font.setPointSizeF(size)
    font.setBold(bold)
    if spacing:
        font.setLetterSpacing(QtGui.QFont.AbsoluteSpacing, spacing)
    font.setStrikeOut(strike)
    return font


def alignment():
    return START


def text_height(text, font, width, align=None):
    """Height of wrapped text at this width."""
    if not text:
        return 0.0
    flags = alignment() if align is None else align
    metrics = QtGui.QFontMetricsF(font)
    return metrics.boundingRect(QtCore.QRectF(0, 0, width, 10000.0), flags, text).height()


def line_height(font):
    return QtGui.QFontMetricsF(font).height()


def draw_text(painter, text, font, x, y, width, colour, align=None, height=None):
    """Draw wrapped text with its top at y; returns the height it used."""
    if not text:
        return 0.0
    flags = alignment() if align is None else align
    box = QtCore.QRectF(x, y, width, height or 10000.0)
    painter.save()
    painter.setFont(font)
    painter.setPen(colour)
    painter.setLayoutDirection(QtCore.Qt.RightToLeft if i18n.is_rtl else QtCore.Qt.LeftToRight)
    painter.drawText(box, flags, text)
    painter.restore()
    return text_height(text, font, width, flags)


def draw_line(painter, text, font, x, y, colour, align=None, width=None):
    """One line that must never wrap: counts, page numbers, short stamps."""
    if not text:
        return
    flags = (alignment() if align is None else align) & ~QtCore.Qt.TextWordWrap
    box = QtCore.QRectF(x, y, width or text_width(text, font) + 2,
                        line_height(font) + 4)
    painter.save()
    painter.setFont(font)
    painter.setPen(colour)
    painter.setLayoutDirection(QtCore.Qt.RightToLeft if i18n.is_rtl else QtCore.Qt.LeftToRight)
    painter.drawText(box, flags, text)
    painter.restore()


def text_width(text, font):
    return QtGui.QFontMetricsF(font).width(text)


def _locale():
    return QtCore.QLocale("ar" if i18n.is_rtl else "en")


def _digits(text):
    """Arabic month names, Western numerals: what an Egyptian report expects."""
    return text.translate(ARABIC_DIGITS)


def date_label(day, pattern="d MMM"):
    return _digits(_locale().toString(QtCore.QDate(day.year, day.month, day.day), pattern))


def today_label(pattern="d MMMM yyyy"):
    return _digits(_locale().toString(QtCore.QDateTime.currentDateTime(), pattern))


# --------------------------------------------------------------------------
# small graphics
# --------------------------------------------------------------------------
def rounded(painter, rect, radius, fill=None, border=None, width=1.0):
    path = QtGui.QPainterPath()
    path.addRoundedRect(QtCore.QRectF(rect), radius, radius)
    if fill is not None:
        painter.fillPath(path, fill)
    if border is not None:
        pen = QtGui.QPen(border)
        pen.setWidthF(width)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.NoBrush)
        painter.drawPath(path)
    painter.setBrush(QtCore.Qt.NoBrush)


def app_mark(painter, rect, colour, tick_colour=PAPER):
    """The app's mark: a rounded tile with a tick, drawn so no file is needed."""
    rounded(painter, rect, rect.width() * 0.30, fill=colour)
    pen = QtGui.QPen(tick_colour)
    pen.setWidthF(max(1.3, rect.width() * 0.115))
    pen.setCapStyle(QtCore.Qt.RoundCap)
    pen.setJoinStyle(QtCore.Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(QtCore.Qt.NoBrush)
    path = QtGui.QPainterPath()
    path.moveTo(rect.x() + rect.width() * 0.26, rect.y() + rect.height() * 0.52)
    path.lineTo(rect.x() + rect.width() * 0.44, rect.y() + rect.height() * 0.70)
    path.lineTo(rect.x() + rect.width() * 0.76, rect.y() + rect.height() * 0.32)
    painter.drawPath(path)


def progress_bar(painter, rect, fraction, colour, track):
    rounded(painter, rect, rect.height() / 2.0, fill=track)
    if fraction > 0:
        filled = QtCore.QRectF(rect)
        filled.setWidth(max(rect.height(), rect.width() * min(1.0, fraction)))
        if i18n.is_rtl:
            filled.moveRight(rect.right())
        rounded(painter, filled, rect.height() / 2.0, fill=colour)


def priority_dots(painter, x, y, level, colour, empty, size=3.2, gap=3.0):
    """Priority as three dots, filled to the level. Reads in black and white."""
    painter.save()
    painter.setPen(QtCore.Qt.NoPen)
    for index in range(3):
        painter.setBrush(colour if index < level else empty)
        painter.drawEllipse(QtCore.QPointF(x + index * (size * 2 + gap) + size, y), size, size)
    painter.restore()


def hairline(painter, x, y, width, colour=LINE, height=0.8):
    painter.fillRect(QtCore.QRectF(x, y, width, height), colour)


def brand_row(painter, y, mark_size, mark_colour, text_colour, size=8.0, spacing=1.6):
    """The app mark and its name, at the start of the line in either language."""
    mark_x = MARGIN if not i18n.is_rtl else A4.width() - MARGIN - mark_size
    app_mark(painter, QtCore.QRectF(mark_x, y, mark_size, mark_size), mark_colour)
    text_x = MARGIN + mark_size + 8 if not i18n.is_rtl else MARGIN
    width = A4.width() - 2 * MARGIN - mark_size - 8
    draw_text(painter, tr("app_name").upper(), _font(size, bold=True, spacing=spacing),
              text_x, y - 1, width, text_colour)


def chip(painter, x, y, colour, size=8.0):
    rounded(painter, QtCore.QRectF(x, y, size, size), 2.0, fill=colour)


# --------------------------------------------------------------------------
# the report
# --------------------------------------------------------------------------
class Report(object):
    """Shared pagination; each design only says how things look."""

    columns = 1
    first_header = 92.0
    header = 46.0

    def __init__(self, tasks, username):
        self.tasks = tasks
        self.username = username
        self.today = datetime.date.today()
        self.done = sum(1 for t in tasks if t.checked)
        self.open = len(tasks) - self.done
        self.overdue = sum(1 for t in tasks
                           if not t.checked and t.due_date() is not None
                           and t.due_date() < self.today)
        groups = {}
        for task in tasks:
            groups.setdefault(task.category or "General", []).append(task)
        ordered = sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0].lower()))
        self.sections = [(name, items, CATEGORY_COLOURS[index % len(CATEGORY_COLOURS)])
                         for index, (name, items) in enumerate(ordered)]
        self.content_width = A4.width() - 2 * MARGIN
        self.column_width = (self.content_width - GUTTER * (self.columns - 1)) / self.columns

    # -- data helpers -----------------------------------------------------
    def due_text(self, task):
        day = task.due_date()
        if day is None:
            return tr("pdf_no_date"), DIM
        late = day < self.today and not task.checked
        return date_label(day), (LATE if late else MUTE)

    def priority_colour(self, task):
        return PRIORITY.get(int(task.importance or 0), LINE)

    # -- layout -----------------------------------------------------------
    def section_height(self):
        return 34.0

    def entry_height(self, task, width):
        raise NotImplementedError

    def draw_entry(self, painter, task, rect, index):
        raise NotImplementedError

    def draw_section(self, painter, name, items, colour, x, y, width):
        raise NotImplementedError

    def draw_page_header(self, painter, page_index, sheet_top):
        raise NotImplementedError

    def header_height(self, page_index):
        return self.first_header if page_index == 0 else self.header

    def top_of(self, page_index):
        return MARGIN + self.header_height(page_index)

    def bottom_of(self):
        return A4.height() - MARGIN - FOOTER

    def block_height(self, kind, payload):
        return (self.section_height() if kind == "section"
                else self.entry_height(payload, self.column_width))

    def balanced_page(self, blocks, limit):
        """Two columns that fit on one sheet are split evenly, not filled left first."""
        heights = [self.block_height(kind, payload) for kind, payload in blocks]
        total = sum(heights)
        if total > 2 * limit:
            return None
        half = total / 2.0
        columns = [[], []]
        cursor = [0.0, 0.0]
        column = 0
        placed = 0.0
        for position, (kind, payload) in enumerate(blocks):
            height = heights[position]
            if column == 0 and columns[0] and placed + height > half:
                following = heights[position + 1] if position + 1 < len(heights) else 0.0
                if kind != "section" or placed + height + following > half:
                    column = 1
            columns[column].append((kind, payload, cursor[column], height))
            cursor[column] += height
            placed += height
        return [{"columns": columns}]

    def plan(self):
        """Fill pages with section headers and entries, never splitting one."""
        blocks = []
        owner = {}
        for name, items, colour in self.sections:
            blocks.append(("section", (name, items, colour)))
            for task in items:
                owner[id(task)] = (name, items, colour)
                blocks.append(("entry", task))

        if self.columns > 1:
            balanced = self.balanced_page(blocks, self.bottom_of() - self.top_of(0))
            if balanced is not None:
                return balanced

        pages = []
        page = {"columns": [[] for _ in range(self.columns)]}
        index = 0
        column = 0
        cursor = 0.0
        limit = self.bottom_of() - self.top_of(0)

        def advance():
            nonlocal page, index, column, cursor, limit
            if column + 1 < self.columns:
                column += 1
            else:
                pages.append(page)
                index += 1
                page = {"columns": [[] for _ in range(self.columns)]}
                column = 0
            cursor = 0.0
            limit = self.bottom_of() - self.top_of(index)

        position = 0
        while position < len(blocks):
            kind, payload = blocks[position]
            height = (self.section_height() if kind == "section"
                      else self.entry_height(payload, self.column_width))
            # a section header never sits alone at the foot of a column
            needed = height
            if kind == "section" and position + 1 < len(blocks):
                needed += self.entry_height(blocks[position + 1][1], self.column_width)
            if cursor + needed > limit + 0.1:
                advance()
                if kind == "section" and position + 1 < len(blocks):
                    continue
                # a column that starts mid-section repeats the heading, so no row
                # ever sits under a heading it belongs to on another page
                if kind == "entry":
                    name, items, colour = owner[id(payload)]
                    if cursor + self.section_height() + height <= limit + 0.1:
                        page["columns"][column].append(
                            ("section", (name, items, colour), cursor, self.section_height()))
                        cursor += self.section_height()
            page["columns"][column].append((kind, payload, cursor, height))
            cursor += height
            position += 1
        pages.append(page)
        return pages

    def paint_page(self, painter, page, index, total):
        painter.save()
        top = self.top_of(index)
        self.draw_page_header(painter, index, MARGIN)
        number = 0
        for slot, column in enumerate(page["columns"]):
            place = (self.columns - 1 - slot) if i18n.is_rtl else slot
            x = MARGIN + place * (self.column_width + GUTTER)
            for kind, payload, cursor, height in column:
                y = top + cursor
                if kind == "section":
                    name, items, colour = payload
                    self.draw_section(painter, name, items, colour, x, y, self.column_width)
                else:
                    number += 1
                    self.draw_entry(painter, payload,
                                    QtCore.QRectF(x, y, self.column_width, height), number)
        self.draw_footer(painter, index, total)
        painter.restore()

    def draw_footer(self, painter, index, total):
        baseline = A4.height() - MARGIN + 6
        mark = QtCore.QRectF(MARGIN if not i18n.is_rtl else A4.width() - MARGIN - 8.4,
                             baseline - 8.4, 8.4, 8.4)
        app_mark(painter, mark, INK)
        font = _font(7.2)
        label = tr("app_name")
        width = text_width(label, font)
        if i18n.is_rtl:
            draw_line(painter, label, font, mark.x() - 6 - width, baseline - 9, DIM)
        else:
            draw_line(painter, label, font, mark.right() + 6, baseline - 9, DIM)
        painter.setFont(font)
        painter.setPen(DIM)
        painter.drawText(QtCore.QRectF(MARGIN, baseline - 9, self.content_width, 12),
                         QtCore.Qt.AlignHCenter | QtCore.Qt.AlignVCenter,
                         tr("pdf_page", index=index + 1, total=total))


# --------------------------------------------------------------------------
# design one: cover, then cards
# --------------------------------------------------------------------------
class CardsReport(Report):
    name = "cards"
    columns = 1
    first_header = 88.0
    header = 52.0

    def draw_cover(self, painter):
        painter.fillRect(QtCore.QRectF(0, 0, A4.width(), A4.height()), NAVY)
        painter.save()
        painter.setPen(QtCore.Qt.NoPen)
        painter.setBrush(QtGui.QColor(255, 255, 255, 16))
        for gx in range(0, int(A4.width()) + 1, 26):
            for gy in range(0, int(A4.height()) + 1, 26):
                painter.drawEllipse(QtCore.QPointF(gx + 13, gy + 13), 1.15, 1.15)
        painter.restore()

        brand_row(painter, MARGIN, 32, BLUE, QtGui.QColor("#8FB6FF"), size=9.5, spacing=2.4)

        title_y = A4.height() * 0.22
        title_font = _font(38, bold=True)
        title_h = draw_text(painter, tr("pdf_title"), title_font, MARGIN, title_y,
                            self.content_width, PAPER)
        draw_text(painter, "%s · %s" % (tr("pdf_for", name=self.username), today_label()),
                  _font(10.5), MARGIN,
                  title_y + max(title_h, line_height(title_font)) + 14,
                  self.content_width, QtGui.QColor("#A7B2C8"))

        # how much of the list is done, drawn as one bar
        fraction = float(self.done) / len(self.tasks) if self.tasks else 0.0
        bar = QtCore.QRectF(MARGIN, A4.height() * 0.45, self.content_width, 4)
        rounded(painter, bar, 2, fill=QtGui.QColor("#1B2740"))
        if fraction:
            filled = QtCore.QRectF(bar)
            filled.setWidth(max(4.0, bar.width() * fraction))
            rounded(painter, filled, 2, fill=BLUE)
        percent = "%d%%" % round(fraction * 100)
        draw_text(painter, percent, _font(8, bold=True), MARGIN,
                  A4.height() * 0.45 + 10, self.content_width, QtGui.QColor("#8FB6FF"),
                  align=END)

        values = ((len(self.tasks), tr("pdf_tasks")), (self.done, tr("status_done")),
                  (self.open, tr("status_open")), (self.overdue, tr("pdf_overdue")))
        column = self.content_width / 4.0
        for index, (value, label) in enumerate(values):
            x = MARGIN + index * column
            draw_text(painter, str(value), _font(25, bold=True), x,
                      A4.height() * 0.45 + 28, column - 8, PAPER)
            draw_text(painter, label.upper(), _font(8, bold=True, spacing=1.2), x,
                      A4.height() * 0.45 + 66, column - 8, QtGui.QColor("#8FB6FF"))

        # what is inside, by category
        legend_y = A4.height() * 0.62
        draw_text(painter, tr("pdf_inside").upper(), _font(8, bold=True, spacing=1.8),
                  MARGIN, legend_y, self.content_width, QtGui.QColor("#5F7290"))
        half = self.content_width / 2.0
        for index, (name, items, colour) in enumerate(self.sections):
            row = index // 2
            slot = index % 2
            left = MARGIN + slot * half
            y = legend_y + 18 + row * 22
            count = str(len(items))
            name_font = _font(9.5)
            count_font = _font(9, bold=True)
            name_w = text_width(name, name_font)
            count_w = text_width(count, count_font)
            group_w = 8 + 6 + name_w + 7 + count_w
            if i18n.is_rtl:
                right = left + half - 12
                chip(painter, right - 8, y + 1, colour, 7.5)
                name_x = right - 14 - name_w
                count_x = name_x - 7 - count_w
            else:
                name_x = left + 14
                count_x = name_x + name_w + 7
                chip(painter, left, y + 1, colour, 7.5)
            draw_line(painter, name, name_font, name_x, y - 2, QtGui.QColor("#D5DEEE"))
            draw_line(painter, count, count_font, count_x, y - 2, QtGui.QColor("#8FB6FF"))

        draw_text(painter, tr("pdf_generated", when=today_label()), _font(8),
                  MARGIN, A4.height() - MARGIN - 2, self.content_width,
                  QtGui.QColor("#5A6A88"))

    def draw_page_header(self, painter, page_index, sheet_top):
        painter.save()
        if page_index == 0:
            brand_row(painter, sheet_top, 15, BLUE, MUTE, size=8.0, spacing=1.4)
            title_font = _font(15, bold=True)
            title_h = draw_text(painter, tr("pdf_title"), title_font, MARGIN,
                                sheet_top + 24, self.content_width, INK)
            meta_y = sheet_top + 24 + max(title_h, line_height(title_font)) - 2
            draw_text(painter, "%s · %s" % (tr("pdf_for", name=self.username), today_label()),
                      _font(8.6), MARGIN, meta_y, self.content_width, MUTE)
            hairline(painter, MARGIN, meta_y + 18, self.content_width, INK, 1.2)
        else:
            draw_text(painter, tr("pdf_title").upper(), _font(8.4, bold=True, spacing=1.2),
                      MARGIN, sheet_top, self.content_width, DIM)
            stamp = "%s · %s" % (self.username, today_label("d MMM yyyy"))
            draw_text(painter, stamp, _font(8.4), MARGIN, sheet_top,
                      self.content_width, DIM,
                      align=END)
            hairline(painter, MARGIN, sheet_top + 20, self.content_width, LINE, 0.8)
        painter.restore()

    def section_height(self):
        return 38.0

    def draw_section(self, painter, name, items, colour, x, y, width):
        painter.save()
        chip_x = x if not i18n.is_rtl else x + width - 8
        chip(painter, chip_x, y + 6, colour, 8)
        draw_text(painter, name, _font(11.5, bold=True),
                  x + 14 if not i18n.is_rtl else x + 30, y + 1, width - 60, INK)
        count_font = _font(9)
        count_w = text_width(str(len(items)), count_font)
        draw_line(painter, str(len(items)), count_font,
                  x + width - count_w - 2 if not i18n.is_rtl else x + 2, y + 3, DIM)
        painter.restore()

    # -- one card ---------------------------------------------------------
    def card_body(self, painter, task, x, y, width):
        """Lay one card's contents out; painter may be None to measure."""
        pad = 15
        inner_w = width - 2 * pad
        top = y + 11
        cursor = top

        title_font = _font(10.5, bold=True, strike=task.checked)
        title_h = text_height(task.text, title_font, inner_w)
        if painter:
            draw_text(painter, task.text, title_font, x + pad, cursor, inner_w,
                      DIM if task.checked else INK)
        cursor += title_h + 4

        due, due_colour = self.due_text(task)
        meta_font = _font(8.4)
        meta_h = line_height(meta_font)
        if painter:
            draw_text(painter, due, meta_font, x + pad, cursor, inner_w, due_colour)
            if task.importance:
                dots_w = 3 * 3.2 * 2 + 2 * 3.0
                dots_x = x + width - pad - dots_w if not i18n.is_rtl else x + pad
                priority_dots(painter, dots_x, cursor + meta_h / 2.0,
                              int(task.importance), self.priority_colour(task),
                              QtGui.QColor("#DCE4F2"))
        cursor += meta_h + 3

        if task.notes:
            notes_font = _font(8.4)
            notes_h = text_height(task.notes, notes_font, inner_w)
            if painter:
                draw_text(painter, task.notes, notes_font, x + pad, cursor, inner_w, DIM)
            cursor += notes_h + 4

        done, total = task.sub_progress()
        if total:
            bar_w = 88.0
            bar_x = x + pad if not i18n.is_rtl else x + width - pad - bar_w
            label = tr("col_steps", done=done, total=total)
            label_font = _font(7.8)
            label_w = text_width(label, label_font)
            if painter:
                progress_bar(painter, QtCore.QRectF(bar_x, cursor + 2, bar_w, 4),
                             float(done) / total, BLUE, QtGui.QColor("#E6ECF8"))
                text_x = bar_x + bar_w + 8 if not i18n.is_rtl else bar_x - 8 - label_w
                draw_line(painter, label, label_font, text_x, cursor, DIM)
            cursor += 13
        return cursor - y + 11

    def entry_height(self, task, width):
        return self.card_body(None, task, 0.0, 0.0, width) + 7

    def draw_entry(self, painter, task, rect, index):
        rect = QtCore.QRectF(rect)
        rect.setHeight(rect.height() - 7)
        rounded(painter, rect, 6, fill=PAPER, border=LINE, width=0.8)
        colour = self.priority_colour(task)
        spine = QtCore.QRectF(rect.x() if not i18n.is_rtl else rect.right() - 3.0,
                              rect.y() + 1, 3.0, rect.height() - 2)
        painter.fillRect(spine, colour if task.importance else QtGui.QColor("#DCE4F2"))
        self.card_body(painter, task, rect.x(), rect.y(), rect.width())


# --------------------------------------------------------------------------
# design two: masthead, two columns, numbered
# --------------------------------------------------------------------------
class EditorialReport(Report):
    name = "editorial"
    columns = 2
    first_header = 108.0
    header = 40.0

    def draw_page_header(self, painter, page_index, sheet_top):
        painter.save()
        if page_index == 0:
            brand_row(painter, sheet_top, 15, INK, MUTE, size=8.0, spacing=1.8)
            title_font = _font(25, bold=True)
            title_h = draw_text(painter, tr("pdf_title"), title_font, MARGIN,
                                sheet_top + 24, self.content_width, INK)
            line = "%s · %s · %d %s" % (tr("pdf_for", name=self.username), today_label(),
                                        len(self.tasks), tr("pdf_tasks").lower())
            meta_y = sheet_top + 24 + max(title_h, line_height(title_font)) + 7
            draw_text(painter, line, _font(8.8), MARGIN, meta_y, self.content_width, MUTE)
            painter.fillRect(QtCore.QRectF(MARGIN, meta_y + 19, self.content_width, 1.6), INK)
        else:
            draw_text(painter, tr("pdf_title").upper(), _font(8.2, bold=True, spacing=1.6),
                      MARGIN, sheet_top, self.content_width, INK)
            stamp = "%s · %s" % (self.username, today_label("d MMM yyyy"))
            draw_text(painter, stamp, _font(8.2), MARGIN, sheet_top,
                      self.content_width, DIM,
                      align=END)
            hairline(painter, MARGIN, sheet_top + 17, self.content_width, INK, 0.8)
        painter.restore()

    def section_height(self):
        return 30.0

    def draw_section(self, painter, name, items, colour, x, y, width):
        painter.save()
        draw_text(painter, "%s  %d" % (name.upper(), len(items)),
                  _font(7.6, bold=True, spacing=1.6), x, y + 6, width, MUTE)
        hairline(painter, x, y + 20, width, QtGui.QColor("#C9D2E4"), 0.7)
        painter.restore()

    def entry_body(self, painter, task, x, y, width, index):
        pad = 26.0
        inner_w = width - pad
        text_x = x + pad if not i18n.is_rtl else x
        number = "%02d" % index
        num_font = _font(8, bold=True)
        num_w = text_width(number, num_font)
        if painter:
            draw_text(painter, number, num_font,
                      x if not i18n.is_rtl else x + width - num_w, y + 1, num_w + 2,
                      QtGui.QColor("#AEB9CC"))
        cursor = y

        title_font = _font(10, bold=True, strike=task.checked)
        title_h = text_height(task.text, title_font, inner_w)
        if painter:
            draw_text(painter, task.text, title_font, text_x, cursor, inner_w,
                      QtGui.QColor("#9AA6BC") if task.checked else INK)
        cursor += title_h + 3

        meta_font = _font(8.2)
        meta_h = line_height(meta_font)
        due, due_colour = self.due_text(task)
        dots_w = 3 * 3.2 * 2 + 2 * 3.0
        done, total = task.sub_progress()
        label = "%d/%d" % (done, total) if total else ""
        label_font = _font(7.8)
        label_w = text_width(label, label_font) if label else 0.0
        if painter:
            draw_text(painter, due, meta_font, text_x, cursor, inner_w, due_colour)
            end = text_x + inner_w
            if task.importance:
                dots_x = end - dots_w if not i18n.is_rtl else text_x
                priority_dots(painter, dots_x, cursor + meta_h / 2.0,
                              int(task.importance), INK, QtGui.QColor("#D3DBEA"))
                if i18n.is_rtl:
                    end -= dots_w + 10
                else:
                    end -= 0
            if label:
                draw_line(painter, label, label_font,
                          end - dots_w - 10 - label_w if not i18n.is_rtl else text_x + dots_w + 10,
                          cursor + 1, MUTE)
        cursor += meta_h + 2

        if task.notes:
            notes_font = _font(8.2)
            notes_h = text_height(task.notes, notes_font, inner_w)
            if painter:
                draw_text(painter, task.notes, notes_font, text_x, cursor, inner_w, DIM)
            cursor += notes_h + 2
        return cursor - y + 11

    def entry_height(self, task, width):
        return self.entry_body(None, task, 0.0, 0.0, width, 0)

    def draw_entry(self, painter, task, rect, index):
        self.entry_body(painter, task, rect.x(), rect.y(), rect.width(), index)


# --------------------------------------------------------------------------
# design three: header band, tiles, striped rows
# --------------------------------------------------------------------------
class DashboardReport(Report):
    name = "dashboard"
    columns = 1
    first_header = 158.0
    header = 44.0

    def __init__(self, tasks, username):
        Report.__init__(self, tasks, username)
        # the cover is measured before it is drawn: an Arabic subtitle sets
        # taller than an English one, and a fixed tile row would cover it
        self.cover = self.cover_metrics()
        self.first_header = max(self.first_header, self.cover["band"] + 16.0)

    def cover_metrics(self):
        title_font = _font(21, bold=True)
        title_h = text_height(tr("pdf_title"), title_font, self.content_width)
        sub_y = MARGIN + 24 + max(title_h, line_height(title_font)) + 5
        sub_h = text_height("%s · %s" % (tr("pdf_for", name=self.username),
                                         today_label()),
                            _font(8.6), self.content_width)
        tile_y = max(MARGIN + 78, sub_y + sub_h + 6)
        return {"title_h": title_h, "sub_y": sub_y, "sub_h": sub_h,
                "tile_y": tile_y, "band": tile_y + 48 + 16 - MARGIN}

    def draw_page_header(self, painter, page_index, sheet_top):
        painter.save()
        if page_index == 0:
            cover = self.cover
            painter.fillRect(QtCore.QRectF(0, 0, A4.width(), MARGIN + cover["band"]), NAVY)
            brand_row(painter, sheet_top, 15, TEAL, QtGui.QColor("#9FE3DA"), size=8.0,
                      spacing=1.8)
            title_font = _font(21, bold=True)
            title_h = draw_text(painter, tr("pdf_title"), title_font, MARGIN,
                                sheet_top + 24, self.content_width, PAPER)
            draw_text(painter, "%s · %s" % (tr("pdf_for", name=self.username), today_label()),
                      _font(8.6), MARGIN,
                      cover["sub_y"],
                      self.content_width, QtGui.QColor("#9AA8C2"))

            tiles = ((len(self.tasks), tr("pdf_tasks"), PAPER),
                     (self.done, tr("status_done"), PAPER),
                     (self.open, tr("status_open"), PAPER),
                     (self.overdue, tr("pdf_overdue"),
                      QtGui.QColor("#FF8FB4") if self.overdue else PAPER))
            gap = 8.0
            tile_w = (self.content_width - gap * 3) / 4.0
            tile_y = cover["tile_y"]
            for index, (value, label, colour) in enumerate(tiles):
                x = MARGIN + index * (tile_w + gap)
                rounded(painter, QtCore.QRectF(x, tile_y, tile_w, 48), 5,
                        fill=QtGui.QColor("#101A2C"),
                        border=QtGui.QColor("#1E2B44"), width=0.8)
                draw_text(painter, str(value), _font(16, bold=True), x + 10,
                          tile_y + 7, tile_w - 20, colour)
                draw_text(painter, label.upper(), _font(7, bold=True, spacing=1.0),
                          x + 10, tile_y + 33, tile_w - 20, QtGui.QColor("#7E8FAE"))
        else:
            draw_text(painter, tr("pdf_title").upper(), _font(8.2, bold=True, spacing=1.4),
                      MARGIN, sheet_top, self.content_width, INK)
            stamp = "%s · %s" % (self.username, today_label("d MMM yyyy"))
            draw_text(painter, stamp, _font(8.2), MARGIN, sheet_top,
                      self.content_width, DIM,
                      align=END)
            hairline(painter, MARGIN, sheet_top + 17, self.content_width, LINE, 0.8)
        painter.restore()

    def section_height(self):
        return 40.0

    def draw_section(self, painter, name, items, colour, x, y, width):
        painter.save()
        chip_x = x if not i18n.is_rtl else x + width - 8
        chip(painter, chip_x, y + 11, colour, 8)
        draw_text(painter, name, _font(12, bold=True),
                  x + 15 if not i18n.is_rtl else x + 30, y + 4, width - 70, INK)
        count_font = _font(8.6, bold=True)
        count_w = text_width(str(len(items)), count_font)
        draw_line(painter, str(len(items)), count_font,
                  x + width - count_w - 2 if not i18n.is_rtl else x + 6, y + 8, DIM)
        hairline(painter, x, y + 30, width, QtGui.QColor("#D8E0EF"), 0.8)
        painter.restore()

    def entry_body(self, painter, task, x, y, width, index):
        pad = 14.0
        side = 86.0
        inner_w = width - 2 * pad - side
        cursor = y + 9

        title_font = _font(10, bold=True, strike=task.checked)
        title_h = text_height(task.text, title_font, inner_w)
        if painter:
            draw_text(painter, task.text, title_font, x + pad, cursor, inner_w,
                      QtGui.QColor("#9AA6BC") if task.checked else INK)

        due, due_colour = self.due_text(task)
        side_x = x + width - pad - side if not i18n.is_rtl else x + pad
        if painter:
            draw_text(painter, due, _font(8.2, bold=True), side_x, cursor, side, due_colour,
                      align=END)
            if task.importance:
                dots_w = 3 * 3.2 * 2 + 2 * 3.0
                due_w = text_width(due, _font(8.2, bold=True))
                dots_x = (side_x + side - due_w - 10 - dots_w if not i18n.is_rtl
                          else side_x + due_w + 10)
                priority_dots(painter, dots_x, cursor + line_height(_font(8.2)) / 2.0,
                              int(task.importance), self.priority_colour(task),
                              QtGui.QColor("#DCE4F2"))
        cursor += title_h + 1

        done, total = task.sub_progress()
        meta = []
        if total:
            meta.append(tr("col_steps", done=done, total=total))
        if task.notes:
            meta.append(task.notes)
        if meta:
            meta_font = _font(8.2)
            text = " · ".join(meta)
            meta_h = text_height(text, meta_font, inner_w)
            if painter:
                draw_text(painter, text, meta_font, x + pad, cursor, inner_w, DIM)
            cursor += meta_h
        return cursor - y + 10

    def entry_height(self, task, width):
        return self.entry_body(None, task, 0.0, 0.0, width, 0) + 1

    def draw_entry(self, painter, task, rect, index):
        rect = QtCore.QRectF(rect)
        rect.setHeight(rect.height() - 1)
        if index % 2 == 0:
            painter.fillRect(rect, SOFT)
        rail = QtCore.QRectF(rect.x() if not i18n.is_rtl else rect.right() - 2.6,
                             rect.y(), 2.6, rect.height())
        painter.fillRect(rail, self.priority_colour(task) if task.importance
                         else QtGui.QColor("#DCE4F2"))
        self.entry_body(painter, task, rect.x(), rect.y(), rect.width(), index)


# --------------------------------------------------------------------------
# entry points
# --------------------------------------------------------------------------
REPORTS = {"cards": CardsReport, "editorial": EditorialReport, "dashboard": DashboardReport}
DEFAULT_DESIGN = "dashboard"


def paint(painter, tasks, username, design="cards", new_page=None):
    new_page = new_page or (lambda: None)
    report = REPORTS[design](tasks, username)
    pages = report.plan()
    if design == "cards":
        report.draw_cover(painter)
        for index, page in enumerate(pages):
            new_page()
            report.paint_page(painter, page, index, len(pages))
    else:
        for index, page in enumerate(pages):
            if index:
                new_page()
            report.paint_page(painter, page, index, len(pages))
    return report


def export_designed_pdf(path, tasks, username, design="cards"):
    """Write the designed report to a PDF."""
    writer = QtGui.QPdfWriter(path)
    writer.setPageSize(QtGui.QPagedPaintDevice.A4)
    # 72 dpi keeps one painter unit equal to one point, so the font metrics used
    # to lay the page out are exactly the metrics the PDF is written with.
    writer.setResolution(72)
    writer.setPageMargins(QtCore.QMarginsF(0, 0, 0, 0), QtGui.QPageLayout.Millimeter)
    painter = QtGui.QPainter()
    painter.begin(writer)

    def new_page():
        writer.newPage()
        painter.resetTransform()

    paint(painter, tasks, username, design, new_page)
    painter.end()
    return path


def render_png_pages(tasks, username, design, prefix, dpi=150):
    """Paint the same pages into PNGs so the layout can be looked at."""
    images = []
    scale = dpi / 72.0
    size = QtCore.QSize(int(A4.width() * scale), int(A4.height() * scale))
    state = {"painter": QtGui.QPainter(), "image": None}

    def start():
        state["image"] = QtGui.QImage(size, QtGui.QImage.Format_RGB32)
        state["image"].fill(QtGui.QColor("white"))
        state["painter"].begin(state["image"])
        state["painter"].scale(scale, scale)

    def new_page():
        state["painter"].end()
        images.append(state["image"])
        start()

    start()
    paint(state["painter"], tasks, username, design, new_page)
    state["painter"].end()
    images.append(state["image"])

    paths = []
    for index, image in enumerate(images):
        out = "%s-%d.png" % (prefix, index + 1)
        image.save(out)
        paths.append(out)
    return paths
