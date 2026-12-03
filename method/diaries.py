from gdo.base.Application import Application
from gdo.core.GDO_User import GDO_User
from gdo.core.GDT_String import GDT_String
from gdo.diary.DiaryAccess import visible_where
from gdo.table.MethodQueryTable import MethodQueryTable
from gdo.ui.GDT_Link import GDT_Link


class diaries(MethodQueryTable):
    """List one row per owner whose diary the current visitor may read."""

    def gdo_connectors(self):
        return 'web'

    def gdo_table(self):
        return GDO_User.table()

    def gdo_table_headers(self):
        return [GDT_String('user_displayname').label('name')]

    def gdo_filtered(self):
        return False

    def gdo_ordered(self):
        return False

    def gdo_searched(self):
        return False

    def gdo_table_query(self):
        scope = visible_where(self._env_user)
        return (super().gdo_table_query().nocache()
                .where(f'EXISTS (SELECT 1 FROM gdo_diaryentry WHERE entry_creator=gdo_user.user_id AND {scope})')
                .order('user_displayname ASC, user_id ASC'))

    def render_user_displayname(self, _field, owner):
        href = self.gdo_module().href('view', f'&owner={int(owner.get_id())}')
        return GDT_Link().href(href).text_raw(owner.get_displayname()).render_cell()

    def gdo_execute(self):
        Application.header('Cache-Control', 'private, no-store')
        return super().gdo_execute()
