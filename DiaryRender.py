from html import escape

from gdo.diary.GDO_DiaryParagraph import GDO_DiaryParagraph
from gdo.markdown.MDConvert import MDConvert


def day_heading(day):
    title = escape(str(day.gdo_val('entry_title') or ''))
    date = escape(str(day.gdo_val('entry_date') or ''))
    return title, date


def render_paragraphs(day_id):
    paragraphs = GDO_DiaryParagraph.table().select().nocache().where(
        f'paragraph_entry={int(day_id)}').order('paragraph_created ASC, paragraph_id ASC').exec()
    parts = []
    for paragraph in paragraphs:
        stamp = escape(str(paragraph.gdo_val('paragraph_created') or ''))
        body = MDConvert.user_html(paragraph.gdo_val('paragraph_body') or '')
        parts.append(f'<div class="diary-paragraph"><time>{stamp} UTC</time>{body}</div>')
    return ''.join(parts)
