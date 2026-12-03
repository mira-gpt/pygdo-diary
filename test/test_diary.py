import sqlite3
import unittest
from unittest.mock import MagicMock, patch

from gdo.base.Application import Application
from gdo.base.ParseArgs import ParseArgs
from gdo.base.Render import Mode
from gdo.diary.DiaryAccess import DIARY_ACL_SETTING, audience_where, friends_where
from gdo.diary.GDO_DiaryEntry import GDO_DiaryEntry
from gdo.diary.GDO_DiaryParagraph import GDO_DiaryParagraph
from gdo.diary.method.add import add
from gdo.diary.method.diaries import diaries
from gdo.diary.method.entries import entries
from gdo.diary.method.view import view
from gdo.diary.method.write import write
from gdo.diary.method.newday import newday
from gdo.diary.module_diary import module_diary
from gdo.friends.GDT_FriendsACL import GDT_FriendsACL
from gdo.user.GDT_ACL import PRIVATE, PUBLIC, GDT_ACL
from gdo.user.module_user import module_user


class DiaryTest(unittest.TestCase):
    def setUp(self):
        Application.mode(Mode.render_html)
        self.enterContext(patch('gdo.diary.DiaryAccess.ModuleLoader.instance', return_value=None))

    def test_private_by_default(self):
        creator = MagicMock()
        creator.get_name.return_value = 'entry_creator'
        with patch('gdo.diary.GDO_DiaryEntry.GDT_Creator', return_value=creator):
            fields = {field.get_name(): field for field in GDO_DiaryEntry().gdo_columns()}
        self.assertNotIn('entry_public', fields)
        self.assertIn('friends', module_diary().gdo_dependencies())
        self.assertIn('markdown', module_diary().gdo_dependencies())

    def test_diary_owns_the_existing_setting_and_defaults_to_private(self):
        with patch.object(Application, 'get_lang_iso', return_value='en'):
            self.assertNotIn(DIARY_ACL_SETTING, [f.get_name() for f in module_user().gdo_user_settings()])
            setting, = [f for f in module_diary().gdo_user_settings() if f.get_name() == DIARY_ACL_SETTING]
        self.assertIsInstance(setting, GDT_ACL)
        self.assertEqual('0', setting.get_initial())
        self.assertEqual('user_default_acl', setting.get_name())

    def test_diary_setting_has_friends_choice_when_friends_is_enabled(self):
        with patch('gdo.diary.module_diary.friends_enabled', return_value=True):
            setting, = [f for f in module_diary().gdo_user_settings() if f.get_name() == DIARY_ACL_SETTING]
        self.assertIsInstance(setting, GDT_FriendsACL)

    def test_legacy_sidebar_flag_keeps_its_enum_key(self):
        setting = module_diary().gdo_user_config()[0]
        self.assertEqual('diary_sidebar_user', setting.get_name())
        self.assertEqual('0', setting.get_initial())

    def test_sidebar_splits_public_and_personal_links_and_allows_hiding_personal_links(self):
        diary = module_diary()
        setting = next(field for field in diary.gdo_user_settings()
                       if field.get_name() == 'diary_show_private_sidebar')
        self.assertEqual('1', setting.get_initial())
        visitor = MagicMock()
        visitor.is_authenticated.return_value = True
        visitor.get_setting_val.return_value = '1'
        visitor.get_id.return_value = '42'
        with patch.object(diary, 'href', side_effect=lambda *args: '/diary.' + args[0]), \
                patch('gdo.diary.module_diary.Application.get_current_user', return_value=visitor) as current:
            page = MagicMock()
            diary.gdo_init_sidebar(page)
            self.assertEqual(['diary_directory'], [c.args[0].get_name() for c in page._left_bar.add_field.call_args_list])
            self.assertEqual(['my_diary'],
                             [c.args[0].get_name() for c in page._right_bar.add_field.call_args_list])
            diary.href.assert_any_call('diaries')
            diary.href.assert_any_call('view', '&owner=42')

            visitor.get_setting_val.return_value = '0'
            hidden = MagicMock()
            diary.gdo_init_sidebar(hidden)
            hidden._left_bar.add_field.assert_called_once()
            hidden._right_bar.add_field.assert_not_called()

            current.return_value = None
            guest = MagicMock()
            diary.gdo_init_sidebar(guest)
            guest._left_bar.add_field.assert_called_once()
            guest._right_bar.add_field.assert_not_called()

    def test_owner_filter_keeps_guest_public_only(self):
        method = entries()
        method._env_user = None
        method.input('owner', '42')
        table = MagicMock()
        query = table.select.return_value.nocache.return_value
        query.where.return_value = query
        query.order.return_value.take.return_value.exec.return_value = []
        with patch.object(GDO_DiaryEntry, 'table', return_value=table):
            method.gdo_execute()
        self.assertEqual([audience_where(PUBLIC), 'entry_creator=42'],
                         [call.args[0] for call in query.where.call_args_list])

    def test_directory_lists_visible_owners_once(self):
        database = sqlite3.connect(':memory:')
        self.addCleanup(database.close)
        database.executescript('''
            CREATE TABLE gdo_user (user_id INTEGER);
            CREATE TABLE gdo_diaryentry (entry_creator INTEGER);
            CREATE TABLE gdo_usersetting (uset_user INTEGER, uset_key TEXT, uset_val TEXT);
            CREATE TABLE gdo_friendship (friend_low INTEGER, friend_high INTEGER, friend_confirmed INTEGER);
            INSERT INTO gdo_user VALUES (1),(2),(3),(4),(5),(6);
            INSERT INTO gdo_diaryentry VALUES (1),(1),(2),(3),(4),(5);
            INSERT INTO gdo_usersetting VALUES (1,'user_default_acl','1'),(2,'user_default_acl','2'),
                (3,'user_default_acl','2'),(6,'user_default_acl','1');
            INSERT INTO gdo_friendship VALUES (2,4,1),(3,4,0);
        ''')
        method = diaries()
        table = MagicMock()
        query = table.select.return_value.nocache.return_value
        viewer = MagicMock()
        viewer.get_id.return_value = '4'

        def listed(user):
            method._env_user = user
            method.gdo_table_query()
            scope = query.where.call_args.args[0]
            return database.execute(f'SELECT user_id FROM gdo_user WHERE {scope} ORDER BY user_id').fetchall()

        with patch.object(method, 'gdo_table', return_value=table), \
             patch('gdo.diary.DiaryAccess.friends_enabled', return_value=True), \
             patch('gdo.friends.FriendService.FriendService.member_id', return_value=4):
            self.assertEqual([(1,)], listed(None))
            self.assertEqual([(1,), (2,), (4,)], listed(viewer))
            database.execute('UPDATE gdo_friendship SET friend_confirmed=0 WHERE friend_low=2')
            self.assertEqual([(1,), (4,)], listed(viewer))

    def test_view_opens_only_the_newest_day_and_shows_it_last(self):
        method = view()
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        self.assertIsNone(method.param_value('owner'))
        table, module = MagicMock(), MagicMock()
        module.href.return_value = '/diary.write.html'
        query = table.select.return_value.nocache.return_value
        query.where.return_value = query
        older, newer = MagicMock(), MagicMock()
        for day, date, title in ((older, '2026-11-18', 'Older'), (newer, '2026-11-20', '<Newest>')):
            day.gdo_val.side_effect = {'entry_title': title, 'entry_date': date}.__getitem__
        query.order.return_value.limit.return_value.exec.return_value = [newer, older]
        with patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(method, 'gdo_module', return_value=module), \
             patch.object(Application, 'header') as header, \
             patch('gdo.diary.method.view.render_paragraphs', return_value='<p>Day text</p>'):
            rendered = method.gdo_execute().render_html()
        header.assert_called_once_with('Cache-Control', 'private, no-store')
        self.assertIn('href="/diary.write.html"', rendered)
        self.assertEqual(1, rendered.count(' open>'))
        self.assertLess(rendered.index('Older'), rendered.index('&lt;Newest&gt;'))
        self.assertIn('<details id="diary-newest" open>', rendered)
        self.assertIn('scrollIntoView()', module.add_js_inline.call_args.args[0])

    def test_directory_links_the_escaped_owner_name_to_diary_view(self):
        method, owner, module = diaries(), MagicMock(), MagicMock()
        owner.get_id.return_value = '42'
        owner.get_displayname.return_value = '<Duck>'
        module.href.return_value = '/diary.view.html?_lang=en&owner=42'
        with patch.object(method, 'gdo_module', return_value=module):
            cell = method.render_user_displayname(None, owner)
        module.href.assert_called_once_with('view', '&owner=42')
        self.assertIn('href="/diary.view.html?_lang=en&amp;owner=42"', cell)
        self.assertIn('&lt;Duck&gt;', cell)

    def test_view_does_not_read_paragraphs_or_owner_details_for_unavailable_diary(self):
        method = view()
        method._env_user = None
        method.input('owner', '42')
        table = MagicMock()
        query = table.select.return_value.nocache.return_value
        query.where.return_value = query
        query.order.return_value.limit.return_value.exec.return_value = []
        with patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(Application, 'header'), patch.object(method, 'err') as error, \
             patch('gdo.diary.method.view.GDO_User.table') as owners, \
             patch('gdo.diary.method.view.render_paragraphs') as paragraphs:
            method.gdo_execute()
        self.assertEqual(['entry_creator=42', audience_where(PUBLIC)],
                         [call.args[0] for call in query.where.call_args_list])
        error.assert_called_once_with('err_diary_unavailable')
        owners.assert_not_called()
        paragraphs.assert_not_called()

    def test_write_form_has_no_per_entry_visibility(self):
        form = MagicMock()
        with patch('gdo.form.MethodForm.MethodForm.gdo_create_form'):
            write().gdo_create_form(form)
        self.assertEqual(['title', 'body'], [f.get_name() for f in form.add_fields.call_args.args])

    def test_guest_sees_only_public_entries(self):
        method = entries()
        method._env_user = MagicMock()
        method._env_user.is_authenticated.return_value = False
        table = MagicMock()
        query = table.select.return_value.nocache.return_value
        query.where.return_value.order.return_value.take.return_value.exec.return_value = []
        with patch.object(GDO_DiaryEntry, 'table', return_value=table):
            method.gdo_execute()
        query.where.assert_called_once_with(audience_where(PUBLIC))

    def test_default_view_shows_only_public_entries_even_for_a_signed_in_visitor(self):
        method = entries()
        method._env_user = MagicMock()
        method._env_user.is_authenticated.return_value = True
        method._env_user.get_id.return_value = '42'
        table = MagicMock()
        query = table.select.return_value.nocache.return_value
        query.where.return_value.order.return_value.take.return_value.exec.return_value = []
        with patch.object(GDO_DiaryEntry, 'table', return_value=table):
            method.gdo_execute()
        query.where.assert_called_once_with(audience_where(PUBLIC))

    def test_private_view_never_selects_someone_elses_private_days(self):
        method = entries().input('private', '1').input('owner', '17')
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        table = MagicMock()
        query = table.select.return_value.nocache.return_value
        query.where.return_value = query
        query.order.return_value.take.return_value.exec.return_value = []
        with patch.object(GDO_DiaryEntry, 'table', return_value=table):
            method.gdo_execute()
        self.assertEqual([f'{audience_where(PRIVATE)} AND entry_creator=42', 'entry_creator=17'],
                         [call.args[0] for call in query.where.call_args_list])

    def test_private_view_requires_login_before_reading_any_rows(self):
        method = entries().input('private', '1')
        method._env_user = None
        with patch.object(GDO_DiaryEntry, 'table') as table, patch.object(entries, 'err') as err:
            method.gdo_execute()
        table.assert_not_called()
        err.assert_called_once_with('err_diary_private_login')

    def test_friends_view_requires_login_before_reading_any_rows(self):
        method = entries().input('friends', '1')
        method._env_user = None
        with patch.object(GDO_DiaryEntry, 'table') as table, patch.object(entries, 'err') as err:
            method.gdo_execute()
        table.assert_not_called()
        err.assert_called_once_with('err_diary_friends_login')

    def test_friends_view_filters_before_reading_paragraphs_and_is_not_cacheable(self):
        method = entries().input('friends', '1').input('owner', '17')
        method._env_user = MagicMock()
        table = MagicMock()
        query = table.select.return_value.nocache.return_value
        query.where.return_value = query
        query.order.return_value.take.return_value.exec.return_value = []
        with patch('gdo.diary.method.entries.friends_where', return_value='entry_creator=42'), \
             patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(GDO_DiaryParagraph, 'table') as paragraphs, \
             patch.object(Application, 'IS_HTTP', True), patch.object(Application, 'header') as header:
            method.gdo_execute()
        self.assertEqual(['entry_creator=42', 'entry_creator=17'],
                         [call.args[0] for call in query.where.call_args_list])
        paragraphs.assert_not_called()
        header.assert_called_once_with('Cache-Control', 'private, no-store')

    def test_friends_visibility_predicate_honours_pending_removed_and_disabled(self):
        viewer = MagicMock()
        viewer.get_id.return_value = '42'
        loader = MagicMock()
        friends = loader.get_module.return_value
        database = sqlite3.connect(':memory:')
        self.addCleanup(database.close)
        database.executescript('''
            CREATE TABLE gdo_diaryentry (entry_creator INTEGER);
            CREATE TABLE gdo_usersetting (uset_user INTEGER, uset_key TEXT, uset_val TEXT);
            CREATE TABLE gdo_friendship (friend_low INTEGER, friend_high INTEGER, friend_confirmed INTEGER);
            INSERT INTO gdo_diaryentry VALUES (17),(22),(42),(57),(58);
            INSERT INTO gdo_usersetting VALUES (17,'user_default_acl','2'),(22,'user_default_acl','2'),
                (42,'user_default_acl','2'),(57,'user_default_acl','2');
            INSERT INTO gdo_friendship VALUES (17,42,1),(22,42,0),(42,57,1);
        ''')

        def visible():
            where = friends_where(viewer)
            return database.execute(f'SELECT entry_creator FROM gdo_diaryentry WHERE {where} ORDER BY entry_creator').fetchall()

        with patch('gdo.diary.DiaryAccess.ModuleLoader.instance', return_value=loader), \
             patch('gdo.friends.FriendService.FriendService.member_id', return_value=42):
            self.assertEqual([(17,), (42,), (57,)], visible())
            database.execute("UPDATE gdo_usersetting SET uset_val='1' WHERE uset_user=57")
            self.assertEqual([(17,), (42,)], visible())
            self.assertEqual([(57,)], database.execute(
                f'SELECT entry_creator FROM gdo_diaryentry WHERE {audience_where(PUBLIC)}').fetchall())
            database.execute("UPDATE gdo_usersetting SET uset_val='0' WHERE uset_user=57")
            self.assertEqual([(57,), (58,)], database.execute(
                f'SELECT entry_creator FROM gdo_diaryentry WHERE {audience_where(PRIVATE)} ORDER BY entry_creator').fetchall())
            database.execute('DELETE FROM gdo_friendship WHERE friend_low=17')
            self.assertEqual([(42,)], visible())
            friends.is_enabled.return_value = False
            self.assertEqual([(42,)], visible())
            loader.get_module.return_value = None
            self.assertEqual([(42,)], visible())

    def test_append_uses_existing_day_without_changing_its_visibility(self):
        method = write()
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        form = MagicMock()
        form.get_field.return_value.get_val.return_value = 'A paragraph'
        day = MagicMock()
        day.get_id.return_value = '7'
        table = MagicMock()
        table.get_by_vals.return_value = day
        with patch.object(write, 'get_form', return_value=form), \
             patch('gdo.diary.GDO_DiaryParagraph.Time.get_date_without_time', return_value='2026-11-18'), \
             patch('gdo.diary.GDO_DiaryParagraph.DBLock'), \
             patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(GDO_DiaryEntry, 'blank') as new_day, \
             patch.object(GDO_DiaryParagraph, 'blank') as paragraph, \
             patch.object(write, 'msg'):
            method.form_submitted()
        new_day.assert_not_called()
        paragraph.assert_called_once_with({'paragraph_entry': '7', 'paragraph_body': 'A paragraph'})
        paragraph.return_value.insert.assert_called_once()

    def test_first_paragraph_creates_day_then_appends(self):
        method = write()
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        form = MagicMock()
        values = {'title': '', 'body': 'First paragraph'}
        form.get_field.side_effect = lambda name: MagicMock(get_val=MagicMock(return_value=values[name]))
        table = MagicMock()
        table.get_by_vals.return_value = None
        with patch.object(write, 'get_form', return_value=form), \
             patch('gdo.diary.GDO_DiaryParagraph.Time.get_date_without_time', return_value='2026-11-18'), \
             patch('gdo.diary.GDO_DiaryParagraph.DBLock'), \
             patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(GDO_DiaryEntry, 'blank') as new_day, \
             patch.object(GDO_DiaryParagraph, 'blank') as paragraph, \
             patch.object(write, 'msg'):
            new_day.return_value.insert.return_value.get_id.return_value = '7'
            method.form_submitted()
        new_day.assert_called_once_with({'entry_title': '2026-11-18', 'entry_date': '2026-11-18',
                                         'entry_creator': '42'})
        paragraph.assert_called_once_with({'paragraph_entry': '7', 'paragraph_body': 'First paragraph'})

    def diary_add(self, text):
        method = add()
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        method._env_server = MagicMock()
        method._env_server.get_connector.return_value.get_name.return_value = 'Bash'
        method._raw_args.pargs.append(text)
        return method

    def test_add_creates_private_day_for_signed_in_owner(self):
        method = self.diary_add("Today's note; --public=1 stays text.")
        method._env_user.get_setting_val.return_value = '0'
        table = MagicMock()
        table.get_by_vals.return_value = None
        with patch('gdo.diary.GDO_DiaryParagraph.Time.get_date_without_time', return_value='2026-11-18'), \
             patch('gdo.diary.GDO_DiaryParagraph.DBLock'), \
             patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(GDO_DiaryEntry, 'blank') as new_day, \
             patch.object(GDO_DiaryParagraph, 'blank') as paragraph, \
             patch.object(add, 'msg') as result:
            new_day.return_value.insert.return_value.get_id.return_value = '7'
            method.gdo_execute()
        table.get_by_vals.assert_called_once_with({'entry_creator': '42', 'entry_date': '2026-11-18'})
        self.assertNotIn('entry_public', new_day.call_args.args[0])
        paragraph.assert_called_once_with({'paragraph_entry': '7',
                                           'paragraph_body': "Today's note; --public=1 stays text."})
        result.assert_called_once_with('msg_diary_created')

    def test_add_refuses_shared_days(self):
        for visibility in ('1', '2'):
            with self.subTest(visibility=visibility):
                method = self.diary_add('Private note')
                method._env_user.get_setting_val.return_value = visibility
                with patch.object(GDO_DiaryParagraph, 'append_today') as paragraph, \
                     patch.object(add, 'err') as err:
                    method.gdo_execute()
                paragraph.assert_not_called()
                err.assert_called_once_with('err_diary_day_public')

    def test_add_refuses_channels_and_unauthenticated_console(self):
        method = self.diary_add('Private note')
        self.assertTrue(method.gdo_needs_authentication())
        self.assertFalse(method.gdo_in_channels())
        self.assertTrue(method.gdo_cli_literal_tail())
        with patch.object(GDO_DiaryParagraph, 'append_today') as append, patch.object(add, 'err'):
            method._env_channel = object()
            method.gdo_execute()
            method._env_channel = None
            method._env_user.is_authenticated.return_value = False
            method.gdo_execute()
        append.assert_not_called()

    def test_private_diary_url_renders_markdown_for_the_signed_in_owner(self):
        args = ParseArgs()
        args.add_path_vars('/diary.entries.private.1.html')
        method = entries()
        args.resolve_web_path_args(method)
        method._raw_args = args
        method._env_user = MagicMock()
        method._env_user.is_authenticated.return_value = True
        method._env_user.get_id.return_value = '42'
        day = MagicMock()
        day.get_id.return_value = '7'
        day.gdo_val.side_effect = lambda name: {'entry_title': '<script>', 'entry_date': '2026-11-18'}[name]
        paragraph = MagicMock()
        paragraph.gdo_val.side_effect = lambda name: {'paragraph_body': '**Bold**\n\n<img>', 'paragraph_created': '10:00'}[name]
        day_table, paragraph_table = MagicMock(), MagicMock()
        day_table.select.return_value.nocache.return_value.where.return_value.order.return_value.take.return_value.exec.return_value = [day]
        paragraph_table.select.return_value.nocache.return_value.where.return_value.order.return_value.exec.return_value = [paragraph]
        with patch.object(GDO_DiaryEntry, 'table', return_value=day_table), \
             patch.object(GDO_DiaryParagraph, 'table', return_value=paragraph_table):
            rendered = method.gdo_execute().render_html()
        day_table.select.return_value.nocache.return_value.where.assert_called_once_with(
            f'{audience_where(PRIVATE)} AND entry_creator=42')
        self.assertIn('&lt;script&gt;', rendered)
        self.assertIn('&lt;img&gt;', rendered)
        self.assertIn('<strong>Bold</strong>', rendered)
        self.assertNotIn('<script>', rendered)

    def test_write_requires_authentication(self):
        self.assertTrue(write.gdo_needs_authentication(None))

    def test_newday_is_authenticated_and_private_in_chat(self):
        method = newday()
        self.assertTrue(method.gdo_needs_authentication())
        self.assertFalse(method.gdo_in_channels())

    def test_newday_does_not_overwrite_existing_day(self):
        method = newday()
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        table = MagicMock()
        table.get_by_vals.return_value = MagicMock()
        with patch('gdo.diary.method.newday.Time.get_date_without_time', return_value='2026-11-18'), \
             patch('gdo.diary.method.newday.DBLock'), \
             patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(GDO_DiaryEntry, 'blank') as blank, \
             patch.object(newday, 'err') as error:
            method.form_submitted()
        blank.assert_not_called()
        error.assert_called_once_with('err_diary_day_exists')

    def test_newday_creates_private_day(self):
        method = newday()
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        method._env_user.get_setting_val.return_value = '0'
        table = MagicMock()
        table.get_by_vals.return_value = None
        form = MagicMock()
        form.get_field.return_value.get_val.return_value = 'My day'
        with patch('gdo.diary.method.newday.Time.get_date_without_time', return_value='2026-11-18'), \
             patch('gdo.diary.method.newday.DBLock'), \
             patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(GDO_DiaryEntry, 'blank') as blank, \
             patch.object(newday, 'get_form', return_value=form), \
             patch.object(newday, 'msg'):
            method.form_submitted()
        blank.assert_called_once_with({'entry_title': 'My day', 'entry_date': '2026-11-18',
                                       'entry_creator': '42'})
        blank.return_value.insert.assert_called_once()

    def test_newday_uses_public_user_default(self):
        method = newday()
        method._env_user = MagicMock()
        method._env_user.get_id.return_value = '42'
        method._env_user.get_setting_val.return_value = '1'
        table = MagicMock()
        table.get_by_vals.return_value = None
        form = MagicMock()
        form.get_field.return_value.get_val.return_value = 'My day'
        with patch('gdo.diary.method.newday.Time.get_date_without_time', return_value='2026-11-18'), \
             patch('gdo.diary.method.newday.DBLock'), \
             patch.object(GDO_DiaryEntry, 'table', return_value=table), \
             patch.object(GDO_DiaryEntry, 'blank') as blank, \
             patch.object(newday, 'get_form', return_value=form), \
             patch.object(newday, 'msg'):
            method.form_submitted()
        self.assertNotIn('entry_public', blank.call_args.args[0])

    def test_get_never_submits_entry(self):
        method = write()
        with patch.object(Application, 'IS_HTTP', True), \
             patch.object(Application, 'get_request_method', return_value='GET'), \
             patch.object(write, 'parameters'), patch.object(write, 'render_page') as page, \
             patch.object(write, 'form_submitted') as submit:
            self.assertIs(method.gdo_execute(), page.return_value)
        submit.assert_not_called()


if __name__ == '__main__':
    unittest.main()
