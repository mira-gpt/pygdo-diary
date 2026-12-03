from gdo.base.Application import Application
from gdo.base.GDO_Module import GDO_Module
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDO_User import GDO_User
from gdo.diary.GDO_DiaryEntry import GDO_DiaryEntry
from gdo.diary.GDO_DiaryParagraph import GDO_DiaryParagraph
from gdo.diary.DiaryAccess import audience_where
from gdo.ui.GDT_Link import GDT_Link
from gdo.user.GDT_ACL import PUBLIC


class module_diary(GDO_Module):
    """Personal diary days with explicit visibility."""

    def gdo_dependencies(self):
        return ['friends', 'markdown']

    def gdo_classes(self):
        return [GDO_DiaryEntry, GDO_DiaryParagraph]

    def gdo_user_settings(self):
        return [
            GDT_Bool('diary_show_private_sidebar').not_null().initial('1'),
        ]

    def gdo_user_config(self):
        return [GDT_Bool('diary_sidebar_user').not_null().initial('0'),
                # Keep the stored enum key on reinstall, without using it for ACLs.
                GDT_Bool('diary_default_public').not_null().initial('0').hidden()]

    def gdo_main_method_name(self):
        return 'entries'

    def gdo_init_sidebar(self, page):
        page._left_bar.add_field(GDT_Link('public_diaries').href(self.href('entries')).text('mt_diary_entries'))
        visitor = Application.get_current_user()
        if (visitor and visitor.is_authenticated()
                and visitor.get_setting_val('diary_show_private_sidebar') != '0'):
            page._right_bar.add_field(GDT_Link('my_private_diary').href(self.href('entries', '&private=1'))
                                      .text('diary_my_private'))
            page._right_bar.add_field(GDT_Link('friends_diaries').href(self.href('entries', '&friends=1'))
                                      .text('diary_friends'))
            page._right_bar.add_field(GDT_Link('write_diary').href(self.href('write')).text('mt_diary_write'))
        for user in GDO_User.table().with_settings([('diary_sidebar_user', '=', '1')]):
            owner = int(user.get_id())
            day = GDO_DiaryEntry.table().select().nocache().where(
                f'entry_creator={owner} AND {audience_where(PUBLIC)}').order(
                'entry_date DESC, entry_id DESC').first().exec().fetch_object()
            if day:
                page._left_bar.add_field(GDT_Link().href(
                    self.href('entries', f'&owner={owner}')
                ).text('diary_sidebar_entry', (user.render_name(),)))
