from gdo.base.ModuleLoader import ModuleLoader
from gdo.friends.GDT_FriendsACL import FRIENDS
from gdo.user.GDT_ACL import PRIVATE, PUBLIC


# Keep the persisted enum key; changing the owner of the setting needs no migration.
DIARY_ACL_SETTING = 'user_default_acl'


def friends_enabled():
    loader = ModuleLoader.instance()
    friends = loader and loader.get_module('friends')
    return bool(friends and friends.is_enabled())


def audience_where(audience):
    # Read the saved setting directly, so revoking access does not rely on an
    # in-process user or settings cache. Missing/invalid values stay private.
    setting = (f"SELECT 1 FROM gdo_usersetting WHERE uset_user=gdo_diaryentry.entry_creator "
               f"AND uset_key='{DIARY_ACL_SETTING}' AND LENGTH(uset_val)=1")
    if audience == PRIVATE:
        return f"NOT EXISTS ({setting} AND uset_val IN ('{PUBLIC}', '{FRIENDS}'))"
    if audience not in (PUBLIC, FRIENDS):
        raise ValueError('Unknown diary audience')
    return f"EXISTS ({setting} AND uset_val='{audience}')"


def friends_where(user):
    own = f'entry_creator={int(user.get_id())}'
    scope = audience_where(FRIENDS)
    if not friends_enabled():
        return f'{scope} AND {own}'

    from gdo.friends.FriendService import FriendService
    from gdo.friends.GDO_Friendship import GDO_Friendship

    try:
        member = FriendService.member_id(user)
    except ValueError:
        return f'{scope} AND {own}'
    table = GDO_Friendship.gdo_table_name()
    return (f'{scope} AND ({own} OR entry_creator IN ('
            f'SELECT friend_high FROM {table} WHERE friend_low={member} AND friend_confirmed=1 '
            f'UNION ALL SELECT friend_low FROM {table} WHERE friend_high={member} AND friend_confirmed=1))')


def visible_where(viewer):
    public = audience_where(PUBLIC)
    if not viewer or not viewer.is_authenticated():
        return public
    owner = int(viewer.get_id())
    return f'({public} OR entry_creator={owner} OR ({friends_where(viewer)}))'
