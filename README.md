# Diary

A small PyGDO diary / blog module. Each user has one entry per UTC day, with
separately timestamped paragraphs in chronological order. The account's
**Default visibility** (`user_default_acl`) applies to all of its diary days,
including past days. It defaults to **Only me**; the other choices are
**Friends only** and **Public**. There is no per-day override. Changing this
setting can share or hide the entire diary. The left sidebar lists public
diaries. Every signed-in user has
**My private diary**, **Friends-only diaries**, and **Write a diary paragraph** in
the right sidebar.
Each view lists up to 100 days and the private view shows only the signed-in
user's own private days. The friends-only view shows the visitor's own
friends-only days and those of confirmed friends. Pending or removed friendships
do not grant access. If Friends is disabled, only the author can read the day.
The public view and featured sidebar links stay public-only. The user setting
`diary_show_private_sidebar` hides the right-hand shortcuts when disabled;
it does not change access or publication.
Staff can enable the `diary_sidebar_user` user configuration to add a sidebar
link to a user's diary when that user has at least one public day. Multiple
users may be featured. Links do not expose private days to other visitors.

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
to append while the account's default visibility is not **Only me**. Its
reply does not echo the paragraph. `diary.write` is still available on the web.
Console input may be logged or visible on a shared screen; use the web form for
personal entries when the console is shared.

Do not store passwords, tokens or other secrets in entries. Like other PyGDO
data, private entries are accessible to server and database administrators.
