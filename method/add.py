from gdo.base.Method import Method
from gdo.core.GDT_Text import GDT_Text
from gdo.diary.GDO_DiaryParagraph import GDO_DiaryParagraph


class add(Method):
    @classmethod
    def gdo_cli_literal_tail(cls):
        return True

    def gdo_connectors(self):
        return 'bash,tcp'

    def gdo_needs_authentication(self):
        return True

    def gdo_in_channels(self):
        return False

    def gdo_parameters(self):
        return [GDT_Text('body').not_null().minlen(1).positional().label('entry_body')]

    def gdo_execute(self):
        if (self._env_channel is not None or not self._env_user or not self._env_user.is_authenticated()
                or not self._env_server or not self.allows_connector()):
            return self.err('err_diary_add_private')
        owner = self._env_user.get_id()
        if not GDO_DiaryParagraph.append_today(owner, self.param_val('body'), private_only=True):
            return self.err('err_diary_day_public')
        return self.msg('msg_diary_created')
