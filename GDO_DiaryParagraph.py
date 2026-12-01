from gdo.base.DBLock import DBLock
from gdo.base.GDO import GDO
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_Object import GDT_Object
from gdo.core.GDT_Text import GDT_Text
from gdo.date.GDT_Created import GDT_Created
from gdo.date.Time import Time
from gdo.diary.GDO_DiaryEntry import GDO_DiaryEntry


class GDO_DiaryParagraph(GDO):
    def gdo_columns(self):
        return [
            GDT_AutoInc('paragraph_id'),
            GDT_Object('paragraph_entry').table(GDO_DiaryEntry.table()).not_null().cascade_delete(),
            GDT_Text('paragraph_body').not_null().minlen(1).maxlen(4096),
            GDT_Created('paragraph_created'),
        ]

    @classmethod
    def append_today(cls, owner, body, *, title=None, public='0', private_only=False):
        date = Time.get_date_without_time()
        with DBLock(f'diary:{owner}:{date}'):
            day = GDO_DiaryEntry.table().get_by_vals({
                'entry_creator': owner, 'entry_date': date,
            })
            if day and private_only and day.gdo_val('entry_public') != '0':
                return False
            if not day:
                day = GDO_DiaryEntry.blank({
                    'entry_title': title or date,
                    'entry_date': date,
                    'entry_public': public,
                    'entry_creator': owner,
                }).insert()
            cls.blank({'paragraph_entry': day.get_id(), 'paragraph_body': body}).insert()
        return True
