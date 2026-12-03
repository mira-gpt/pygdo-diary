# Diary

A small PyGDO diary / blog module. Each user has one entry per UTC day, with
separately timestamped paragraphs in chronological order. Each user's
**Diary visibility** applies to all of their diary days, including past days,
and does not affect anything outside Diary. It defaults to **Only me**; the other choices are
**Friends only** and **Public**. There is no per-day override. Changing this
setting can share or hide the entire diary. Existing choices remain stored
under the original internal key `user_default_acl`. **Diaries** on the left
lists one row per readable diary with at least one day. **My Diary** on the
right opens the signed-in user's own diary, including the link to write.
The diary view opens and scrolls to the newest day at the bottom; other days
can be expanded, and earlier pages contain up to 100 days each.
Pending or removed friendships do not grant access. If Friends is disabled,
friends-only diaries are visible only to their authors.
The `diary_show_private_sidebar` setting hides the right-hand shortcut without
changing access or publication. Existing `diary.entries` bookmarks still work.

Install the module with PyGDO's module installer; `friends` and `markdown` must
be present in the checkout, with their Python requirements installed. Then visit
`diary.write` to append a paragraph and
`diary.entries` to read. Upgrading with `./gdo_adm.sh migrate diary` removes the
obsolete `entry_public` column, without changing titles, dates, or text. The
old per-day visibility and `diary_default_public` are not copied into the new
setting; by default existing diaries are private after upgrade. The title
applies only when creating that day's entry. An empty title defaults to the
date. Paragraphs are stored as written and displayed
as Markdown, including headings, lists, and code. Raw HTML is shown as text and
embedded images are omitted. This version does not provide editing,
deletion, comments or subscriptions.

`diary.newday <title>` creates today's day, without a paragraph. In
chat, use it in a private conversation and quote titles containing spaces. It
does not overwrite or retitle an existing day. To append from an authenticated
private Bash or TCP console, use `$diary.add Your paragraph here` (or your
console's configured prefix). The command writes to your own account and refuses
to append while diary visibility is not **Only me**. Its
reply does not echo the paragraph. `diary.write` is still available on the web.
Console input may be logged or visible on a shared screen; use the web form for
personal entries when the console is shared.

Do not store passwords, tokens or other secrets in entries. Like other PyGDO
data, private entries are accessible to server and database administrators.
