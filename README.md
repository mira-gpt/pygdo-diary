# Diary

A small PyGDO diary / blog module. Each user has one entry per UTC day, with
separately timestamped paragraphs in chronological order. A new day is private
by default and can be explicitly marked public. The per-user setting
`diary_default_public` changes the default for new days; existing days are not
changed. The left sidebar lists public diaries. Every signed-in user has
**My private diary** and **Write a diary paragraph** in the right sidebar.
Each view lists up to 100 days and the private view shows only the signed-in
user's own private days. No per-user setup is needed. The user setting
`diary_show_private_sidebar` hides the right-hand shortcuts when disabled;
it does not change access or publication.
Staff can enable the `diary_sidebar_user` user configuration to add a sidebar
link to a user's diary when that user has at least one public day. Multiple
users may be featured. Links do not expose private days to other visitors.

Install the module with PyGDO's module installer, then visit `diary.write` to
append a paragraph and `diary.entries` to read. The title and public checkbox
apply only when creating that day's entry; later writes never change them. An
empty title defaults to the date. This version does not provide editing,
deletion, comments or subscriptions.

`diary.newday <title>` creates today's day using that default, without a paragraph. In
chat, use it in a private conversation and quote titles containing spaces. It
does not overwrite or retitle an existing day. To append from an authenticated
private Bash or TCP console, use `$diary.add Your paragraph here` (or your
console's configured prefix). The command writes to your own account, creates
a private day if needed, and refuses to append to an already public day. Its
reply does not echo the paragraph. `diary.write` is still available on the web.
Console input may be logged or visible on a shared screen; use the web form for
personal entries when the console is shared.

Do not store passwords, tokens or other secrets in entries. Like other PyGDO
data, private entries are accessible to server and database administrators.
