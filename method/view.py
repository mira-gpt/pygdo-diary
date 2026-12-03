from html import escape

from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.base.Trans import t
from gdo.core.GDO_User import GDO_User
from gdo.core.GDT_UInt import GDT_UInt
from gdo.diary.DiaryAccess import visible_where
from gdo.diary.DiaryRender import day_heading, render_paragraphs
from gdo.diary.GDO_DiaryEntry import GDO_DiaryEntry
from gdo.message.GDT_HTML import GDT_HTML
from gdo.ui.GDT_Link import GDT_Link


class view(Method):
    PAGE_SIZE = 100

    def gdo_connectors(self):
        return 'web'

    def gdo_parameters(self):
        return [GDT_UInt('owner').min(1).not_null(False), GDT_UInt('page').min(1).initial('1').not_null()]

    def gdo_execute(self):
        Application.header('Cache-Control', 'private, no-store')
        viewer = self._env_user
        own_id = int(viewer.get_id()) if viewer and viewer.is_authenticated() else None
        owner_id = self.param_value('owner') or own_id
        if not owner_id:
            return self.err('err_diary_unavailable')

        index = self.param_value('page')
        days = list(GDO_DiaryEntry.table().select().nocache()
                    .where(f'entry_creator={int(owner_id)}')
                    .where(visible_where(viewer)).order('entry_date DESC, entry_id DESC')
                    .limit(self.PAGE_SIZE + 1, (index - 1) * self.PAGE_SIZE).exec())
        own_diary = owner_id == own_id
        # Do not distinguish a private or missing diary for a different viewer.
        if not days and not own_diary:
            return self.err('err_diary_unavailable')
        owner = viewer if own_diary else GDO_User.table().get_by_id(str(owner_id))
        if not owner:
            return self.err('err_diary_unavailable')

        module = self.gdo_module()
        title = t('diary_my_view') if own_diary else t('diary_sidebar_entry', (owner.get_displayname(),))
        parts = [f'<h1>{escape(title)}</h1>']
        if own_diary:
            parts.append(GDT_Link().href(module.href('write')).text('mt_diary_write').render_html())
        if len(days) > self.PAGE_SIZE:
            parts.append(GDT_Link().href(module.href('view', f'&owner={owner_id}&page={index + 1}'))
                         .text('diary_older_days').render_html())
        if index > 1:
            parts.append(GDT_Link().href(module.href('view', f'&owner={owner_id}&page={index - 1}'))
                         .text('diary_newer_days').render_html())

        for day in reversed(days[:self.PAGE_SIZE]):
            heading, date = day_heading(day)
            newest = ' id="diary-newest" open' if index == 1 and day is days[0] else ''
            parts.append(f'<details{newest}><summary><time>{date}</time> — {heading}</summary>'
                         f'{render_paragraphs(day.get_id())}</details>')
        if not days:
            parts.append(f'<p>{escape(t("diary_no_days"))}</p>')
        elif index == 1:
            module.add_js_inline("window.addEventListener('load', () => { if (!location.hash) "
                                  "document.getElementById('diary-newest')?.scrollIntoView(); }, {once: true});")
        return GDT_HTML().html(''.join(parts))
