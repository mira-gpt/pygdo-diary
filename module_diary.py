from gdo.base.Application import Application
from gdo.base.GDO_Module import GDO_Module
from gdo.core.GDT_Bool import GDT_Bool
from gdo.diary.GDO_DiaryEntry import GDO_DiaryEntry
from gdo.diary.GDO_DiaryParagraph import GDO_DiaryParagraph
from gdo.diary.DiaryAccess import DIARY_ACL_SETTING, friends_enabled
from gdo.ui.GDT_Link import GDT_Link
from gdo.user.GDT_ACL import GDT_ACL, PRIVATE


class module_diary(GDO_Module):
    """Personal diary days with explicit visibility."""

    def gdo_dependencies(self):
        return ['friends', 'markdown', 'table']

    def gdo_classes(self):
        return [GDO_DiaryEntry, GDO_DiaryParagraph]

    def gdo_user_settings(self):
        acl_type = GDT_ACL
        if friends_enabled():
            from gdo.friends.GDT_FriendsACL import GDT_FriendsACL
            acl_type = GDT_FriendsACL
        return [
            acl_type(DIARY_ACL_SETTING).not_null().initial(PRIVATE).label('diary_visibility'),
            GDT_Bool('diary_show_private_sidebar').not_null().initial('1'),
        ]

    def gdo_user_config(self):
        # Keep the old enum keys on reinstall without exposing obsolete settings.
        return [
            GDT_Bool('diary_sidebar_user').not_null().initial('0').hidden(),
            GDT_Bool('diary_default_public').not_null().initial('0').hidden(),
        ]

    def gdo_main_method_name(self):
        return 'diaries'

    def gdo_init_sidebar(self, page):
        page._left_bar.add_field(GDT_Link('diary_directory').href(self.href('diaries')).text('mt_diary_diaries'))
        visitor = Application.get_current_user()
        if (visitor and visitor.is_authenticated()
                and visitor.get_setting_val('diary_show_private_sidebar') != '0'):
            owner = int(visitor.get_id())
            page._right_bar.add_field(GDT_Link('my_diary').href(self.href('view', f'&owner={owner}'))
                                      .text('diary_my_view'))
