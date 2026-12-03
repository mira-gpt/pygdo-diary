from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_UInt import GDT_UInt
from gdo.diary.GDO_DiaryEntry import GDO_DiaryEntry
from gdo.diary.DiaryAccess import audience_where, friends_where
from gdo.diary.DiaryRender import day_heading, render_paragraphs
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
            title, date = day_heading(day)
            sections.append(f'<section><h2>{title}</h2><p>{date} (UTC)</p>{render_paragraphs(day.get_id())}</section>')
        return GDT_HTML().html(''.join(sections))
