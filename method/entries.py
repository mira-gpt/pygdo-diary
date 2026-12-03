import html

from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_UInt import GDT_UInt
from gdo.diary.GDO_DiaryEntry import GDO_DiaryEntry
from gdo.diary.GDO_DiaryParagraph import GDO_DiaryParagraph
from gdo.diary.DiaryAccess import audience_where, friends_where
from gdo.markdown.MDConvert import MDConvert
from gdo.message.GDT_HTML import GDT_HTML
from gdo.user.GDT_ACL import PRIVATE, PUBLIC


class entries(Method):
    """Select public, private, or friends-only days before reading paragraphs."""

    def gdo_needs_authentication(self):
        return False

    def gdo_connectors(self):
        return 'web'

    def gdo_parameters(self):
        return [GDT_UInt('owner').min(1).not_null(False),
                GDT_Bool('private').initial('0').not_null(),
                GDT_Bool('friends').initial('0').not_null()]

    def gdo_execute(self):
        user = self._env_user
        authenticated = user and user.is_authenticated()
        where = audience_where(PUBLIC)
        if Application.IS_HTTP:
            Application.header('Cache-Control', 'private, no-store')
        if self.param_value('private'):
            if not authenticated:
                return self.err('err_diary_private_login')
            where = f'{audience_where(PRIVATE)} AND entry_creator={int(user.get_id())}'
        elif self.param_value('friends'):
            if not authenticated:
                return self.err('err_diary_friends_login')
            where = friends_where(user)
        query = GDO_DiaryEntry.table().select().nocache().where(where)
        owner = self.param_val('owner')
        if owner:
            query.where(f'entry_creator={int(owner)}')
        days = query.order(
            'entry_date DESC, entry_id DESC').take(100).exec()
        sections = []
        for day in days:
            day_id = int(day.get_id())
            paragraphs = GDO_DiaryParagraph.table().select().nocache().where(
                f'paragraph_entry={day_id}').order('paragraph_created ASC, paragraph_id ASC').exec()
            parts = []
            for paragraph in paragraphs:
                stamp = html.escape(str(paragraph.gdo_val('paragraph_created') or ''))
                body = MDConvert.user_html(paragraph.gdo_val('paragraph_body') or '')
                parts.append(f'<div class="diary-paragraph"><time>{stamp} UTC</time>{body}</div>')
            title = html.escape(str(day.gdo_val('entry_title') or ''))
            date = html.escape(str(day.gdo_val('entry_date') or ''))
            sections.append(f'<section><h2>{title}</h2><p>{date} (UTC)</p>{"".join(parts)}</section>')
        return GDT_HTML().html(''.join(sections))
