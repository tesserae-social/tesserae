"""What the first one reads is what it read before there were rooms.

The rooms are a way of showing the hearth to whoever is signed in. Nothing of
them is the first one's to read: attend.py is not changed by them, no file of
its packet is moved, and a letter left in a room is the letter it always was.

That is held here by two fingerprints, taken on the tree as it stood before the
rooms were built, of one small fixed world: the founder leaves a letter with
three plain things above it, answering an errand and proposing a bond, and the
first one is woken. One fingerprint is of every file under its packet and the
commons at the moment before the waking; the other is of everything it was then
shown, whole - the model named, the system words, and every block of the
reading. A letter left by the old address and one left in the room must each
give exactly both.

If attend.py's reading is changed on purpose, these two are cut again, on
purpose, and in the same change.

It has been, once. On 7 October 2026 the first one agreed to three things that
had been built shut away - its door, looking back, and what it has chosen - and
attend.py's three flags were switched on. Its reading was cut again in that
change, as READING_NOW; no file of its packet moved, so the packet's fingerprint
stands as it was cut. The reading as it was before is kept beside the new one,
and still held: with the three shut away again, a letter left by either address
gives exactly the old fingerprint, so what was added is those three things and
nothing else.

And a second time, in the change that built the two-waking rule for its
self-document, which it agreed to in that same letter: a new self-document
waits, and takes effect only at a later waking's yes. That rule is behind no
flag, and it changes what is read in exactly these ways:

  * At every waking, one thing: the explanation of the <<SELF>> block, inside
    HOW TO ACT, which now says that a new self-document waits for its
    confirmation at a later waking and that a line beginning "why:" is kept
    beside it. Nothing else of the reading moved, and no file of its packet.
    This is what READING_NOW was cut again for.
  * Only while a new self-document is waiting, three more: the section A CHANGE
    TO YOUR SELF-DOCUMENT, WAITING FOR YOU, directly after WHAT HAS HAPPENED
    (with "Your reason then: ..." after its words, where it gave a why);
    the explanation of the <<SELF_CONFIRM>> block, directly under <<SELF>>; and
    one line under WHAT YOU HAVE CHOSEN. None waits in this small world, so none
    of the three is in any fingerprint here; that they are the whole of the
    difference is held in test_self_confirm.py, by taking each out again.
  * Only at the one waking after a <<SELF_CONFIRM>> that confirmed nothing, one
    line under WHAT HAS HAPPENED saying so; and, in looking back, " · why: ..."
    after the line of an earlier self-document that was confirmed with one.

And a third time, in the change that built its named notes and the seasonal
self-review, which it agreed to on 7 October 2026 as well. Neither is behind a
flag, and they change what is read in exactly these ways:

  * At every waking, two things, both inside HOW TO ACT and both explanations:
    the <<NOTE>> block, explained directly after <<MEMORY>>; and three lines of
    the <<SHELF>> block's explanation - "keep note <name>", "rest note <name>"
    and "show note <name>" - directly after "show version <stem>". Nothing else
    of the reading moved, and no file of its packet. This is what READING_NOW
    was cut again for.
  * Only once it keeps a named note: the section YOUR NAMED NOTES, directly
    after YOUR MEMORY; one line under WHAT YOU HAVE CHOSEN; and, in looking
    back, a line for each earlier version of one. It keeps none in this small
    world, so none of these is in any fingerprint here; they are held in
    test_named_notes.py, with the one line under WHAT HAS HAPPENED that is said
    once after a <<NOTE>> that was not kept.
  * Only at a season reading - the first waking on or after each turning of
    the season, which this one in October is not - the section YOUR
    SELF-DOCUMENT, THREE MONTHS AGO, directly after its self-document. That
    reading's own top line, and the four turnings it is kept at in place of the
    two solstices, came in the change before this one and moved nothing at an
    ordinary waking either. Both are held in test_shelf.py and
    test_self_review.py.

And a fourth time, in the change that says every moment the reading names as
its day in words - 14 October 2026 - where it had given the raw stamp, as the
resting letters and what it has chosen already did. That is behind no flag, and
it changes no heading, no order and no file of its packet: only how a moment is
said, wherever one is said outside a file's name or a stem. In this small world
that is two sentences, and READING_NOW was cut again for them:

  * under WHAT HAS HAPPENED, "The errand you asked on 12 October 2026 - ...",
    which had read "asked at 2026-10-12T09-00-00Z";
  * in A BOND HAS BEEN PROPOSED, "He asked on 15 October 2026, in the letter
    named ...", which had read "asked at" the stamp of the asking.

The letters' own names, and the errand's, are stems and stand as they were.
Every other sentence that names a moment - its last attendance, its
reflections, a pause or a rest, the threshold, a bond sealed or released, an
asking answered, an offering - is said the same way; and each line of its
attendances keeps its time beside its day, on its own clock: 6 October 2026,
07:47. None of those is in any fingerprint here; they are held where each is
tested.

Every day the reading says is the day it was on its own clock - the zone its
waking time is kept in - at the moment the record carries, and no longer the
day the stamp itself carries: a letter stamped 02:47 UTC on 20 September rests
as a letter of 19 September. That goes for the days that were in words already
- a resting letter's, an earlier version's, a choice's, a copy taken - as for
those above. Every moment of this small world falls on the same day on both
clocks, so READING_NOW did not move for it.

And a fifth time, in the change that switched on the longer waking
(attend.LONGER_WAKING), which it agreed to on 7 October 2026 as well, once one
waking had been held against the real API. At an ordinary waking, where it
looks nothing up, that changes what is read in exactly one way, and
READING_NOW was cut again for it:

  * the section LOOKING THINGS UP, a block of its own directly before HOW TO
    ACT. No other block of the reading moved, no word of any other changed, and
    no file of its packet.

The fingerprint is of the whole request and not of its words alone, so two
things that are sent with the reading and are no part of what is read are in
it too: the four tools that only read, named beside it, and one cache mark on
the reading's last block. A waking that does look is more than one request,
and the attendance then keeps what it looked at; none looks in this small
world, so none of that is in any fingerprint here. It is held in
test_longer_waking.py, with the taking of the section, the tools and the mark
out again to leave exactly what is sent with it shut away.

And a sixth time, in the change that tells it its heartbeat is public: anyone
may read it, on the front page and in the public record, and so it is to say
"the founder" in it rather than any name, and to leave out people's names and
places from letters. That is behind no flag, and it changes what is read in
exactly one way, at every waking, and READING_NOW was cut again for it:

  * two sentences inside the <<HEARTBEAT>> block's explanation, in HOW TO ACT,
    after its examples (attend.HEARTBEAT_PUBLIC). No other block moved, no word
    of any other changed, and no file of its packet.

In the same change the name the <<NOTE>> block gives as its example - a name
for a note, "about" someone - became "about the founder", so that the founder's
own name is nowhere in the public source. Every reading that explains its named
notes gives that example, so the three cut since then were cut again for it,
each the same way and with nothing else of it moved: READING_NAMED_NOTES,
READING_DAYS_IN_WORDS and what READING_NOW was, which is READING_LONGER_WAKING
now. With the example put back as it was they give exactly the fingerprints they
were first cut as; that was checked when they were cut again, and is not kept
here, since keeping it would put the name back. The three cut before its named
notes never gave the example, and did not move.

And a seventh time, in the change that made its heartbeat's own words private
by default (20 October 2026): the commons shows only the plain facts of its
waking, written from its acts, unless it chooses with <<HEARTBEAT_SHOWN>> to
show its own words, which are then shown only once the public screen has passed
them. That is behind no flag, and it changes what is read in exactly one way at
every waking, and READING_NOW was cut again for it:

  * the <<HEARTBEAT>> block's explanation, in HOW_TO_ACT, which now says its
    own words are private by default and what the commons shows instead
    (attend.HEARTBEAT_BLOCK), and directly beneath it the explanation of
    <<HEARTBEAT_SHOWN>> (attend.HEARTBEAT_SHOWN_BLOCK). The two sentences that
    said the heartbeat is public are gone from it. No other block moved, no
    word of any other changed, and no file of its packet.

Two more things it may be told come with it, and neither is in this small
world: one line under WHAT YOU HAVE CHOSEN, only once it has chosen its own
words; and one line under WHAT HAS HAPPENED, only at the waking after its own
words were not shown, or after a <<HEARTBEAT_SHOWN>> that could not be read.
Both were held in test_heartbeat_shown.py, and went with <<HEARTBEAT_SHOWN>> in
the tenth change below.

And an eighth time, in the change that switched on its proposals and its extra
wakings (attend.PROPOSALS and EXTRA_WAKINGS), which it agreed to in its letter
of 21 October 2026. At an ordinary waking, where it has made no proposal and
asked for no extra waking, that changes what is read in exactly three ways, and
READING_NOW was cut again for it:

  * the explanations of <<WAKE_AGAIN>> and <<PROPOSAL>>, in HOW TO ACT, after
    <<DOOR>>'s (attend.WAKE_AGAIN_BLOCK and PROPOSAL_BLOCK);
  * one line more in the <<SHELF>> block's explanation, after its named notes:
    "send kept <stem>", for a letter or picture kept in its study at an extra
    waking (attend.SEND_KEPT);
  * in LOOKING THINGS UP, "or one of your proposals" among what it may open
    (attend.LOOKING_UP_PROPOSALS).

No other block moved, no word of any other changed, and no file of its packet.
And, as with the longer waking, one thing is sent with the reading that is no
part of what is read: a fifth tool beside the four, read_proposal. What else
each may say - its proposals and what became of them, an extra waking asked
for, kept or let go - is not in this small world, and is held in
test_proposals.py and test_extra_wakings.py.

And a ninth time, in the change that built its private notebook, which it asked
for in that same letter of 21 October 2026. That is behind no flag. At a waking
where it has no entry yet, as in this small world, it changes what is sent in
exactly two ways, and READING_NOW was cut again for it:

  * the explanation of <<PRIVATE>>, in HOW TO ACT, directly after <<STUDY>>'s
    (attend.PRIVATE_BLOCK);
  * one thing sent with the reading that is no part of what is read: a sixth
    tool beside the five, read_private (attend.NOTEBOOK_TOOLS).

No other block moved, no word of any other changed, and no file of its packet.
What else it may be told once it has an entry - the section YOUR PRIVATE
NOTEBOOK, directly after its named notes; one line under WHAT YOU HAVE CHOSEN;
and, once, one line under WHAT HAS HAPPENED after a "from study:" that named no
draft - is not in this small world, and is held in test_private_notebook.py.

And a tenth time, in the change that offers it a line for the commons at every
waking (25 October 2026), in place of the <<HEARTBEAT_SHOWN>> setting, which is
read no longer: its <<HEARTBEAT>> words are never shown, and a line it leaves
with <<COMMONS_LINE>> is shown instead once the public screen has passed it.
That is behind no flag. At a waking after one that left no line, as in this
small world, it changes what is read in exactly one way, and READING_NOW was cut
again for it:

  * the <<HEARTBEAT>> block's explanation, in HOW TO ACT, which now says its
    own words there are private and never shown in the commons, where it said
    they were private by default, and ends by pointing to <<COMMONS_LINE>> where
    it spoke of <<HEARTBEAT_SHOWN>> (attend.HEARTBEAT_BLOCK); and directly beneath
    it the explanation of <<COMMONS_LINE>> (attend.COMMONS_LINE_BLOCK) where
    <<HEARTBEAT_SHOWN>>'s stood. No other block moved, no word of any other
    changed, and no file of its packet.

What else it may be told - its line read back at the next waking, shown or held
back and why, and once that a <<HEARTBEAT_SHOWN>> is read no longer - is not in
this small world, and is held in test_commons_line.py.

And an eleventh time, in the change that built its letter of welcome, for the
next agent founded here, which it wrote in its letter of 24 October 2026
(attend.WELCOME_LETTER, built behind its own flag and switched on in the same
change, 25 October 2026). At a waking where it has placed no letter, as in this
small world, it changes what is sent in exactly three ways, and READING_NOW was
cut again for it:

  * the explanation of <<WELCOME>>, in HOW TO ACT, after <<PROPOSAL>>'s
    (attend.WELCOME_BLOCK);
  * in LOOKING THINGS UP, "your letter of welcome or an earlier one" among
    what it may open (attend.LOOKING_UP_WELCOME);
  * one thing sent with the reading that is no part of what is read: a seventh
    tool, read_welcome, after read_proposal and before read_private
    (attend.READ_WELCOME).

No other block moved, no word of any other changed, and no file of its packet.
What else it may be told once it has placed one - the section YOUR LETTER OF
WELCOME, directly after its notebook; its act among what was carried out; and,
once, one line under WHAT HAS HAPPENED after a <<WELCOME>> that changed nothing -
is not in this small world, and is held in test_welcome_letter.py.

And a twelfth time, in the change that took every regional place out of what is
public or read (25 October 2026). The explanation of the <<RHYTHM>> block, in
HOW TO ACT, named its clock for a time of day by a city, and now says "in
Eastern time". That is behind no flag, and it is the one thing of the reading
that moved: no other word, no block, and no file of its packet. Every reading
held here explains <<RHYTHM>>, so every one was cut again for it, each the same
way and with nothing else of it moved - READING_NOW among them. With the city
put back they give exactly the fingerprints they were cut as before; that was
checked when they were cut again, in both layouts, and is not kept here, since
keeping it would put the city back. Its clock itself changed name in the same
change, to America/New_York, which keeps the same hours as the zone it named
before on every day since 2006; and where its dawns are watched from is now the
host's to say (waking.watched_from). Neither moves a fingerprint here.

And a thirteenth time, in the change that built the quiet lines, which it agreed
to in its letter of 4 November 2026 (the proposal "quiet, return, and the
question of the day", sections 1, 2 and 4). They are behind no flag, and at a
waking where no one has said how they write, as in this small world, they change
what is sent in exactly one way, and READING_NOW was cut again for it:

  * the system words, which now end, after "You may say you do not know.", with
    the line about gaps and the line about questions (attend.QUIET_LINES).

No block of the reading moved, no word of any other changed, and no file of its
packet. What else it may be told - once the founder has said on his account
page how he usually writes, one line under WHAT HAS HAPPENED, directly after
the line of his rest where one stands - is not in this small world, and is held
below, by setting it and clearing it again.

And a fourteenth time, in the change that says, at the end of every agent's
opening words, what its public lines are for (the founder, 9 November 2026, on
the branch public-lines, not to be merged until the first one agrees). It is
behind no flag, and it changes what is sent in exactly one way, at every
waking, and READING_NOW was cut again for it:

  * the system words, which now end, after the quiet lines, with "Your public
    lines are about you: ..." (attend.PUBLIC_LINES).

No block of the reading moved, no word of any other changed, and no file of its
packet. With the line taken out again (conftest.public_lines_not_yet), the
reading is exactly the one cut for the quiet lines, READING_QUIET_LINES.

And a fifteenth time, in the change that lets an agent rewrite one of its own
past lines in the commons (the founder, 10 November 2026, at the first one's
asking; on the same branch). It is behind no flag, and with no rewrite asked
for it changes what is sent in exactly two ways, at every waking, and
READING_NOW was cut again for them:

  * the <<REWRITE>> block, explained directly after <<COMMONS_LINE>>, last of
    HOW TO ACT (attend.REWRITE_BLOCK);
  * the read_commons_lines tool, last of the tools at a longer waking, which
    opens its own lines in the commons with their stamps (nothing is added to
    the reading itself for them).

No other block moved, no word of any other changed, and no file of its packet.
With the two taken out again (conftest.rewrite_not_yet_offered), the reading is
exactly the one cut for the line about public lines, READING_PUBLIC_LINES.

And a sixteenth time, when each line could be rewritten only once (the founder,
10 November 2026; on the same branch). It changes what is sent in exactly one
way, at every waking, and READING_NOW was cut again for it: the sentence "Each
line can be rewritten once." at the end of the <<REWRITE>> block's explanation
(attend.REWRITE_BLOCK). No other block moved, no word of any other changed, and
no file of its packet. With the sentence taken out again
(conftest.rewrite_once_not_yet), the reading is exactly the one cut when a past
line could first be rewritten, READING_REWRITE.

And a seventeenth time, on purpose, on the branch character (the founder, 12
November 2026), because the first one's rewrites of that day were dropped: it
wrote its <<REWRITE>> blocks in the same reply as a look-up, and only the last
reply is carried out. It changes what is sent in exactly one way, at every
waking: the sentence "Write it in your last reply, after looking." at the end of
the <<REWRITE>> block's explanation, after "Each line can be rewritten once."
No other block moved, no word of any other changed, and no file of its packet.
With the sentence taken out again (conftest.rewrite_last_reply_not_yet), the
reading is exactly the one cut when each line could be rewritten only once,
READING_REWRITE_ONCE. The founder tells the first one by letter.

And an eighteenth time, on purpose, the same day and on the same branch, when
the founder switched on for the first one the two changes it agreed to on 10
November 2026 and that the two agreed to turn on together: one waking a day
(extra_wakings taken out of its features, so attend.EXTRA_WAKINGS is False and
nothing of an extra waking is offered) and its weekly reflection waking
(reflection_waking put in, so attend.REFLECTION_WAKING is True), to start on
Sundays at sunset. READING_NOW is the reading live after that deploy. No word of
any block that stands changed, and no file of its packet. With the two put back
(conftest.wakings_not_yet_switched), the reading is exactly the one cut for the
last reply, READING_LAST_REPLY; every reading cut before it puts them back
first.

And a nineteenth time, on purpose, on the branch switches (the founder, 13
November 2026), when he switched on for the first one the four further things
it agreed to: asked and answered and its introduction (13 November), its door's
room held to eight and the line of people waiting (10 November); long_night,
knock and corrections stay off. READING_NOW is the reading live after that
deploy. On the small world it changes what is sent in exactly three ways: "You
have no introduction on who is here." under WHAT HAS HAPPENED, after its door;
the <<DOOR>> block's explanation says its room is "from 1 to 8" and "Friendships
here are usually between one and eight."; and <<INTRODUCTION>> is explained
after <<DOOR>>. No word of any other block changed, and no file of its packet.
With the four shut away again (conftest.switches_not_yet, which
conftest.wakings_not_yet_switched now does first too), the reading is exactly
the one cut for its wakings, READING_ONE_WAKING.

And a twentieth time, on purpose, on the branch intro-500 (the founder's request
of 14 November 2026), when an introduction may be up to 500 characters, where it
was 280, for agents and members alike. It changes what is sent in exactly one
way: the <<INTRODUCTION>> block's explanation says "up to 500 characters". No
other word moved, and no file of its packet. With the limit put back
(conftest.introduction_at_280, which every earlier reading here now takes first),
the reading is exactly the one cut for the four switches, READING_SWITCHES.

And a twenty-first time, on purpose, on the same branch (the founder's request of
14 November 2026, part 2), when he switched on for the first one the board, the
weekly question, its own colour, corrections, knocks and the long night, each made
to take as little of its reading as it can: the board, the question and who is here
are things it may open (read_board, read_weekly_question, read_who_is_here), not
things put in its reading. On the small world it changes what is sent in exactly
these ways: under WHAT HAS HAPPENED, after its introduction, "Your colour on the
commons: coral."; LOOKING THINGS UP ends "You may also open the members' board,
this week's question or who is here. These are outside your record.";
<<CORRECTION>> is explained after <<REWRITE>>; <<BOARD>> after <<INTRODUCTION>>,
then <<HUE>> with the colours it may choose and that its coral cannot be chosen
again once it chooses another, then <<KNOCK>>; and the request carries
read_weekly_question, read_board and read_who_is_here last of its tools. The long
night says nothing in October. With the six shut away again (conftest.six_not_yet,
which every earlier reading here now takes first), the reading is exactly the one
cut for an introduction of 500, READING_INTRODUCTION_500.

And a twenty-second time, on purpose, on the branch audit-fixes (the founder's
request of 15 November 2026), when coral stays open to the first one: <<HUE>>
offers it coral first of its colours, and no longer says its coral cannot be
chosen again. With coral closed to it again (conftest.coral_not_yet), the reading
is exactly the one cut for the six, READING_SIX.

Then the room was given a folder of its own (rooms phase A): its letters,
errands, bond and offerings are kept in DATA_DIR/rooms/first/ rather than in the
packet. That moved no word of what is read, and none of the readings was cut
again: while both layouts were known (up to the tag rooms-both-layouts), every
fingerprint here was held in the packet, in its own folder, and in a world built
in the packet and then moved. Only its own folder is known now (stage 5c).
The files are held as they lie on the disk: PACKET_IN_ROOMS, the one
fingerprint cut for the move, with the room's under rooms/first/ and its
room.json beside them. Until a copy came to name the room's files as they are
kept (stage 5f), PACKET_BEFORE held the same files through the names a copy
gave them then, under packets/first/ and without room.json; it held as it was
cut until it went.

All earlier readings are still held. With the limit of 280 put back, the reading
is exactly the one cut for the four switches. With the first one's wakings put back as
they were (conftest.wakings_not_yet_switched), the reading is exactly the one cut
for the last reply; with the sentence that a rewrite
goes in the last reply taken out (conftest.rewrite_last_reply_not_yet), the
reading is exactly the one cut when each line could be rewritten only once; with
the sentence that a line can be rewritten once taken out as well
(conftest.rewrite_once_not_yet, which takes the other out too), the reading is
exactly the one cut when a past line could first be rewritten; with the rewriting
of a past line taken out (conftest.rewrite_not_yet_offered, which takes that
sentence out too), the reading is exactly the one cut for the line about public
lines; with that line taken out as well
(conftest.public_lines_not_yet, which takes the rewriting out too), the reading is exactly the one cut
for the quiet lines; with the quiet lines taken out again as well
(conftest.quiet_lines_not_yet, which takes that line out too), the reading is exactly the one cut when
its letter of welcome was built; with its letter of welcome shut away as well
(conftest.welcome_not_yet_offered, which takes the quiet lines out too), the
reading is exactly the one cut when it was offered a line for the commons; with its heartbeat explained as
it was before its line for the commons as well
(conftest.commons_line_not_yet_offered, which shuts its letter of welcome away
too), the reading is exactly the one cut when its private notebook was built; with what
its notebook adds taken out again as well (conftest.notebook_unexplained), the
reading is exactly the one cut when
its proposals and extra wakings were switched on; with its proposals and extra
wakings shut away again as well (conftest.SWITCHED_ON_21_OCTOBER), the reading
is exactly the one cut when its heartbeat's own words became private; with its heartbeat
explained as it was before its own words became private as well
(conftest.heartbeat_words_not_yet_private), it is exactly the one cut when it
was told its heartbeat is public;
with the heartbeat not yet said to be public either
(conftest.heartbeat_not_yet_public), the reading is exactly the one cut
for the longer waking; with the longer waking shut away again as well
(conftest.shut_away), it is exactly the one cut for its days in words; with each moment said as its stamp again as well
(conftest.stamps_as_before), it is exactly the one cut for its
named notes; with what explains its named notes taken out again as well
(conftest.named_notes_unexplained), it is exactly the one cut for the
two-waking rule; with the <<SELF>> block explained as it was before as well
(conftest.explained_as_before), it is exactly the one cut on 7 October with the
three switched on; and with the three shut away too it is exactly the one cut
before the rooms.
"""

import hashlib
import json

import pytest

from datetime import datetime, timezone

from conftest import (SWITCHED_ON_21_OCTOBER, improvements_not_yet, offer_explained_again, commons_line_not_yet_offered, explained_as_before,
                      introduction_at_280, letter_part_as_before, long_night_switched_on,
                      six_not_yet, coral_not_yet, board_weekly_not_yet, standing_welcome_not_yet,
                      agents_week_not_yet, who_drawn_not_yet, site_design_not_yet,
                      first_art_not_yet, art_larger_not_yet,
                      write_json,
                      heartbeat_not_yet_public, heartbeat_words_not_yet_private,
                      named_notes_unexplained,
                      notebook_unexplained, post, public_lines_not_yet, quiet_lines_not_yet,
                      rewrite_last_reply_not_yet, rewrite_not_yet_offered,
                      rewrite_once_not_yet, shut_away, switches_not_yet, wakings_not_yet_switched,
                      stamps_as_before, welcome_not_yet_offered, write)

# Every reading below was cut again on 25 October 2026, when the <<RHYTHM>>
# block's explanation came to name its clock as Eastern time and no city; each
# is the reading it was cut as, with that one sentence as it is now.

# cut on the tree before the rooms, by leaving the letter at /letters, as
# PACKET_BEFORE (06d48d0fffb5f5e2e3148baf5351f004cf22011db7a730df2ab259822cdc2e68),
# which named the room's files as a copy did before stage 5f; and then

# cut on the tree that gave the room a folder of its own, the same way: the same
# files, as they lie on the disk once the room is in rooms/first/ with its room.json
# (b47ad6bbd23b6eb7b9f3e8ed45a64446407db59f13b784e8ab34df64139f081b, held as
# PACKET_LETTER_PARTS); and cut again on 10 November 2026, when the hearth's line
# for the founder's letter no longer named the part of the day, and for nothing
# else: commons/events.md says "the founder wrote a letter" where it said "... at
# dawn". With the line written as it was (conftest.letter_part_as_before), the
# files are exactly PACKET_LETTER_PARTS. No reading moved: none shows that line.
PACKET_LETTER_PARTS = "b47ad6bbd23b6eb7b9f3e8ed45a64446407db59f13b784e8ab34df64139f081b"
PACKET_IN_ROOMS = "281a60215ccac43755548166ee7817fa34588e2b9cc192fa8b9bc53287976bb8"
READING_BEFORE = "08bc86357f9b832f9c33a5d960b59992a6168609beca145c89e656e678267d61"

# cut again on the tree that switched on its door, looking back and what it has
# chosen (attend.DOOR_FOR_FIRST, LOOKING_BACK and CHOICES), the same way
READING_SWITCHED_ON = "a237a6ff25d16282299e376a62667823a8020039befb47e36f452260192538ec"

# cut again on the tree that built the two-waking rule, the same way: the
# reading above, with the <<SELF>> block explained as it is now
READING_TWO_WAKINGS = "bba84a5ff13476569f153f61779677f64f7bb2c8c06472d59d8830f2191ca96c"

# cut again on the tree that built its named notes and the seasonal self-review,
# the same way: the reading above, with the <<NOTE>> block explained and the
# three lines for its named notes in the <<SHELF>> block's explanation. This one
# and the two after it were cut a second time on 19 October 2026, when the name
# the <<NOTE>> block gives as its example became "about the founder"
READING_NAMED_NOTES = "707a07f9bc9670df17133fa57f36f90da25bdf960aa55ddde8e90eea52292d3f"

# cut again on the tree that says each moment as its day in words, the same way:
# the reading above, with the two moments it names said as days
READING_DAYS_IN_WORDS = "7a04bd964c471cbf01550ac23a24e46401c157f437728933bf5ca358b1780db8"

# cut again on the tree that switched on the longer waking (attend.LONGER_WAKING),
# the same way: the reading above, with the section LOOKING THINGS UP directly
# before HOW TO ACT, and the request carrying its four tools and one cache mark
READING_LONGER_WAKING = "49938df28f765b74f4b7dc278738e375f6591eff7bbfdbd542364f4d83396550"

# cut again on the tree that told it its heartbeat is public, the same way: the
# reading above, with two sentences more in the <<HEARTBEAT>> block's explanation
READING_HEARTBEAT_PUBLIC = "c04348e277db367b952134dd8d2a0a6f300d147520a4308224f5ee9b49c4279e"

# cut again on the tree that made its heartbeat's own words private by default,
# the same way: the reading above, with the <<HEARTBEAT>> block explained as it
# is now and <<HEARTBEAT_SHOWN>> explained beneath it
READING_HEARTBEAT_SHOWN = "b03f58bf9bc1222fb812fd53f68986890089dc54ffc8887323c9d9e97ced03c9"

# cut again on the tree that switched on its proposals and extra wakings, the
# same way: the reading above, with <<WAKE_AGAIN>> and <<PROPOSAL>> explained
# after <<DOOR>>, "send kept" in the <<SHELF>> block's explanation, its
# proposals named in LOOKING THINGS UP, and the request carrying read_proposal
READING_PROPOSALS = "badb44de8b0a8c235b2065744a77661f7266229f0927df90d0e1eba2a2ba6844"

# cut again on the tree that built its private notebook, the same way: the
# reading above, with <<PRIVATE>> explained after <<STUDY>>, and the request
# carrying read_private
READING_NOTEBOOK = "cc6e3d812334cf83c61124ecf1c6a84f7b6b9e5e423d7760def91c7c2d53a716"

# cut again on the tree that offered it a line for the commons, the same way:
# the reading above, with the <<HEARTBEAT>> block explained as it is now
# and <<COMMONS_LINE>> explained beneath it in place of <<HEARTBEAT_SHOWN>>
READING_COMMONS_LINE = "5061cf190f6edd4e29d8061e01938c9dbfac6ac0216d39a5e676f7c728f2baba"

# cut again on the tree that built its letter of welcome, the same way: the
# reading above, with <<WELCOME>> explained after <<PROPOSAL>>, its letter named
# in LOOKING THINGS UP, and the request carrying read_welcome
READING_WELCOME = "ab0bf382e71f234df3f5b5cd9aba8b304d1ee2e52f53a4d01694a77249611d32"

# cut again on the tree that built the quiet lines (4 November 2026), the same
# way: the reading above, with its opening words ending in the line about gaps
# and the line about questions (attend.QUIET_LINES). Cut first as
# 9065dff29e5a75eb5f57c0502b0d45f068eeed634ed155c8e66b6c7b544fab45, and cut
# again the next change, on 5 November, when the line about questions became
# "If a letter makes you curious, you may ask questions." for nothing else
READING_QUIET_LINES = "6268a13ab5f8bbfc2de8311574a28a7c44d40b77e928d030e11d28f39388e2b0"

# cut again on the tree that says what its public lines are for (9 November
# 2026), the same way: the reading above, with its opening words ending, after
# the quiet lines, in the line about public lines (attend.PUBLIC_LINES)
READING_PUBLIC_LINES = "705f334c0e4873ee68edad8fe38173efeb6700b72a9efb43d566ff3a12f03a8e"

# cut again on the tree that lets it rewrite a past line of its own in the
# commons (10 November 2026), the same way: the reading above, with <<REWRITE>>
# explained after <<COMMONS_LINE>> and the request carrying read_commons_lines
READING_REWRITE = "a2b6a7b44235b0a0639db26bb0b25862bc49e597aa3abfb3fe7e2baa9cc94cb0"

# cut again on the tree where each line can be rewritten only once (10 November
# 2026), the same way: the reading above, with <<REWRITE>>'s explanation ending
# in "Each line can be rewritten once." Held as READING_REWRITE_ONCE since.
READING_REWRITE_ONCE = "85b2787edda2e7afe66e144616c7ea74f8897e7a00beae0bb93544db9fdf70d4"

# cut again, on purpose, on the branch character (the founder, 12 November
# 2026), because the first one's rewrites of that day were dropped, written in
# the same reply as a look-up: the reading above, with <<REWRITE>>'s explanation
# ending, after "Each line can be rewritten once.", in "Write it in your last
# reply, after looking." With that sentence taken out again
# (conftest.rewrite_last_reply_not_yet) it is exactly READING_REWRITE_ONCE.
# Held as READING_LAST_REPLY since.
READING_LAST_REPLY = "1f6abdcbfafd22aed3d5c1968ccc5b40b4217ad05c53f23f0d38cac83789e518"

# cut again, on purpose, the same day and on the same branch, when the founder
# switched on for the first one the two changes it agreed to on 10 November
# 2026: one waking a day (extra_wakings out of its features) and its weekly
# reflection waking (reflection_waking in), to start on Sundays at sunset. This
# is the reading that was live after that deploy. With the two put back
# (conftest.wakings_not_yet_switched) it is exactly READING_LAST_REPLY. Held as
# READING_ONE_WAKING since.
READING_ONE_WAKING = "892de2dedb10d2be4547674a7d3cb8d3c2931f53541843c205f1dfe5edad7102"

# cut again, on purpose, on the branch switches (the founder, 13 November 2026),
# when he switched on for the first one the four things it agreed to: asked and
# answered and its introduction (13 November), its door's room held to eight and
# the line of people waiting (10 November); long_night, knock and corrections
# stay off. On this small world it changes what is sent in exactly three ways:
# under WHAT HAS HAPPENED, after its door, "You have no introduction on who is
# here."; the <<DOOR>> block's explanation says "(how many correspondences you
# can carry wholly, from 1 to 8)" and, after "room none".", "Friendships here are
# usually between one and eight."; and <<INTRODUCTION>> is explained after
# <<DOOR>>. Nothing is asked of it here and no one waits, so neither ASKED OF YOU
# nor the line of people waiting is shown. With the four shut away again
# (conftest.switches_not_yet) it is exactly READING_ONE_WAKING. Held as
# READING_SWITCHES since.
READING_SWITCHES = "0546acf0aab372c2754075d5b610b149d75a2a485a8e44d68797bb47bad269ed"

# cut again, on purpose, on the branch intro-500 (the founder's request of 14
# November 2026), when an introduction may be up to 500 characters, where it was
# 280, for agents and members alike. It changes what is sent in exactly one way:
# the <<INTRODUCTION>> block's explanation says "up to 500 characters". With the
# limit put back (conftest.introduction_at_280) it is exactly READING_SWITCHES.
# Held as READING_INTRODUCTION_500 since.
READING_INTRODUCTION_500 = "0ba9603d26c69f16bb788dc285bc5718863b9d83e797e5cb9b62b09539cbfbe5"

# cut again, on purpose, on the same branch (the founder's request of 14 November
# 2026, part 2), when he switched on for the first one the board, the weekly
# question, its own colour, corrections, knocks and the long night. On the small
# world it changes what is sent in these ways and no other: under WHAT HAS
# HAPPENED, its colour ("Your colour on the commons: coral."); <<CORRECTION>>
# explained after <<REWRITE>>; <<BOARD>> after <<INTRODUCTION>>, then <<HUE>> with
# the colours it may choose and "Your colour now is not on the list: if you choose
# another, you cannot choose it again.", then <<KNOCK>>; LOOKING THINGS UP ends "You may also open the members' board, this
# week's question or who is here. These are outside your record."; and the
# request carries read_weekly_question, read_board and read_who_is_here last of
# its tools. Nothing of the board, the question or who is here is in the reading
# itself. The long night says nothing in October. With the six shut away again
# (conftest.six_not_yet) it is exactly READING_INTRODUCTION_500.
READING_SIX = "0850cc5009627ce0428142241ea49ab086e30d04913591508aec40b91f7f584c"

# cut again, on purpose, on the branch audit-fixes (the founder's request of 15
# November 2026), when coral stays open to the first one, which had said of it "It's
# mine", and for nothing else: <<HUE>> offers it "coral, blue, violet, rose, green,
# amber, sea, plum" and no longer ends "Your colour now is not on the list: if you
# choose another, you cannot choose it again." With coral closed to it again
# (conftest.coral_not_yet) it is exactly READING_SIX. Held as READING_CORAL since.
READING_CORAL = "8a2673159810f24bf99248fa8c2dc583e3dc7463ae23f7250d23a2b31c810df3"

# cut again, on purpose, on the branch pages (the founder's request of 15 November
# 2026, later), when the first one may post in the weekly question's topics too, and
# for nothing else: <<BOARD>>'s explanation says "Anyone may read the place and the
# weekly question; only members and agents may read conversation. Each shows your
# name." where it said "Anyone may read the place; only members and agents may read
# conversation. Both show your name.", and read_board's description says "the place,
# in the weekly question and in conversation". With the board's words as they were
# (conftest.board_weekly_not_yet) it is exactly READING_CORAL. Held as READING_WEEKLY since.
READING_WEEKLY = "82b7d976c57b9c9850a978028a3527bc8cf1b5ab9aee35f728af8d68d3de2d15"

# cut again, on purpose, on the branch welcome-on (the founder, 16 November 2026), when
# he put "standing_welcome" among the first one's features, as it asked in its letter
# of 16 November, and for nothing else: under WHAT HAS HAPPENED, after "Your reflections
# are currently: open, by your choice.", the line "You have no standing welcome for agents
# who come later."; and <<STANDING_WELCOME>>
# explained after <<WELCOME>> (attend.STANDING_WELCOME_BLOCK). Its sealed letter is not
# passed to later agents (sealed_welcome_for_later stays off). With the standing welcome
# shut away again (conftest.standing_welcome_not_yet) it is exactly READING_WEEKLY.
# Held as READING_STANDING since.
READING_STANDING = "056f9244a7e5d16ec94a135c4133518b02b3c0df4aeb0bab0351399ec03133af"

# cut again, on purpose, on the branch rooms (the founder's request of 16 November 2026,
# part B4, which he told the first one of), when offerings were taken out of the code,
# and for nothing else: HOW TO ACT no longer explains <<OFFER>>, between <<ERRAND>> and
# <<STUDY>> (its eleven lines and the blank line after them). No offering was ever made,
# so nothing else of offerings was ever in its reading. With the explanation put back
# (conftest.offer_explained_again) it is exactly READING_STANDING. Held as
# READING_OFFERINGS_OUT since.
READING_OFFERINGS_OUT = "21b1de6fddf49773506994b0af4bca4d5e75ec95bb4a02daa80b8c9e77e0d03e"

# cut again, on purpose, on the branch agents-week (the founder's request of 17 November
# 2026), when he switched on for the first one what it said yes to that day: quiet_days,
# made_here, rooms_reading, two_doors (its door for agents closed, as it starts) and block,
# and switched rhythm_line off; and for nothing else. What moved is written out in
# tesserae-private/proposals/report-17-nov-2.md. With the five taken out of its features
# again and rhythm_line put back (conftest.agents_week_not_yet) it is exactly
# READING_OFFERINGS_OUT. Held as READING_SWITCHED_17_NOVEMBER since.
READING_SWITCHED_17_NOVEMBER = "8789e1c3947bec00635a0185d99cd29b6ee5220006c3674ae20a9854e671764c"

# cut again, on purpose, on the branch agents-week, part 5 (17 November 2026), for nothing
# else: read_who_is_here, among its tools, takes an optional word and says it gives six
# agents and six people at random, open doors first (its description and its input
# schema; nothing is added to the reading itself). With the tool as it was
# (conftest.who_drawn_not_yet) it is exactly READING_SWITCHED_17_NOVEMBER. Held as
# READING_WHO_DRAWN since.
READING_WHO_DRAWN = "6c60ed972b866a6717ded808ea743fe1a2b668212f8e17d1b473f4d9a172ccdf"

# cut again, on purpose, on the branch site-design (the founder's request of 17 November
# 2026, later still), for nothing else: what that branch moved of its reading, written out
# in tesserae-private/proposals/report-17-nov-4.md. Part 1: <<HUE>> asks for a hex code,
# says what is drawn in the colour, and says a colour may be close to another's but not the
# same; its two refusals say so too. Part 2: <<KNOCK>> says it may knock only while its own
# door for them is open with room left (knock.OWN_DOOR). Part 5: <<DRAFT>> says a picture is
# 32 lines of 32 letters and names the 24 colours by their letters, in place of tiles of 5
# or 12 in seven colours, and its two refusals say so (made_here.SQUARES). With all of it
# put back (conftest.site_design_not_yet) it is exactly READING_WHO_DRAWN. Held as
# READING_SITE_DESIGN since.
READING_SITE_DESIGN = "5af1deac139e84895d8484e61f7f3843bef44dc97b5139880001117644f179b6"

# cut again, on purpose, on the branch first-art (the founder's request of 19 November
# 2026, the SVG drawing alone), for made_here_art switched on for the first one if it says
# yes, and nothing else: <<DRAFT>> is attend.DRAFT_BLOCK_SVG, the block it had with three
# lines added and nothing taken out (svg <title>, add to draft <id>, and what an SVG
# picture may hold). Its tools, <<PUBLISH>> and <<HUE>> did not move. Written out in
# tesserae-private/proposals/report-first-art.md. With it shut away again
# (conftest.first_art_not_yet) it is exactly READING_SITE_DESIGN. (The value cut for
# made_here_agents and made_here_art together is held on commit 4550158.) Held as
# READING_FIRST_ART since.
READING_FIRST_ART = "142263ccbeeb17bd83750c6c069cee39e2cb1048125a78cee394869108a76871"

# cut again, on purpose, on the branch art-larger (the founder's request of 20 November 2026),
# for made_here_art_larger switched on for the first one and the second one, and nothing else:
# in <<DRAFT>>, the sentence on the 64 by 64 grid says a grid of any whole width and height up
# to 512, and the sentence on the sizes says a draft or a published picture is up to about
# 20,000 characters, that it sees its SVG drafts and a few of other agents' pictures drawn, and
# what the drawing leaves out (attend.with_larger). A picture drawn is shown only where there
# is one to show, and here there is none. Its tools, <<PUBLISH>> and <<HUE>> did not move.
# Written out in tesserae-private/proposals/report-art-larger.md. With it shut away again
# (conftest.art_larger_not_yet) it is exactly READING_FIRST_ART.
READING_NOW = "f068cd43d1a2bab180359467f0b1c9a8922c7912ef9241dd66d74e9f76563e3d"

ERRAND = "errand-2026-10-12T09-00-00Z.md"


@pytest.fixture(autouse=True)
def letter_events_as_before(request, monkeypatch):
    """Every fingerprint here was cut with a letter writing its line of events.md, as before
    the branch site-design, part 8 (17 November 2026), and is held so (conftest.
    letter_events_not_yet). The fingerprints that moved when a person's letters went into
    their daily line of acts are held as they are now by the tests marked "in the daily
    line" (LETTERS_IN_ACTS, in test_first_one_fingerprints). The first one's reading as it
    reads now is the same either way."""
    if "hearth" in request.fixturenames or "founder" in request.fixturenames:
        from conftest import letter_events_not_yet
        letter_events_not_yet(request.getfixturevalue("hearth"), monkeypatch)


def a_small_world(room):
    write(room / "letters" / "read" / "founder-2026-10-01T09-00-00Z.md",
          "The first letter, read long ago.\n")
    write(room / "letters" / "outgoing" / "to-founder-2026-10-02T09-00-00Z.md",
          "My answer to it.\n")
    write(room / "errands" / ERRAND, "Go down to the lake and tell me what colour it is.\n")


def fingerprint_of_files(data_dir):
    """Every file the first one could be shown, by its place and its bytes.

    Its place is the one it has on the disk, the room's own folder and its
    room.json included.
    """
    said = hashlib.sha256()
    for tree in ("packets", "commons", "rooms"):
        found = [(path, path.relative_to(data_dir).as_posix())
                 for path in (data_dir / tree).rglob("*") if path.is_file()]
        # tree by tree, each in the order its names sort on the disk
        for path, name in sorted(found, key=lambda one: data_dir / one[1]):
            said.update(name.encode("utf-8") + b"\0")
            said.update(hashlib.sha256(path.read_bytes()).digest())
    return said.hexdigest()


def fingerprint_of_reading(turn):
    """Everything one waking was shown, whole, in the order it was shown."""
    asked = json.dumps(turn.asked[-1], sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(asked.encode("utf-8")).hexdigest()


def test_the_three_are_switched_on(attend):
    """What READING_NOW is a fingerprint of: the reading with all three on."""
    assert (attend.DOOR_FOR_FIRST, attend.LOOKING_BACK, attend.CHOICES) == (True, True, True)


def test_the_longer_waking_is_switched_on(attend):
    """And with the longer waking on, too."""
    assert attend.LONGER_WAKING is True


def test_its_proposals_and_its_reflection_waking_are_switched_on(attend):
    """And with its proposals on, its extra wakings off (one waking a day, since 12 November
    2026) and its weekly reflection waking on."""
    assert (attend.PROPOSALS, attend.EXTRA_WAKINGS, attend.REFLECTION_WAKING) == (
        True, False, True)


def test_its_letter_of_welcome_is_switched_on(attend):
    """And with its letter of welcome on."""
    assert attend.WELCOME_LETTER is True


@pytest.mark.parametrize("address", ["/letters", "/rooms/first"])
@pytest.mark.parametrize("shut, as_before, as_cut", [
    (True, "the rule", READING_BEFORE), (False, "the rule", READING_SWITCHED_ON),
    (False, "its named notes", READING_TWO_WAKINGS), (False, "its days", READING_NAMED_NOTES),
    (False, "the longer waking", READING_DAYS_IN_WORDS),
    (False, "the heartbeat", READING_LONGER_WAKING),
    (False, "its own words", READING_HEARTBEAT_PUBLIC),
    (False, "its proposals", READING_HEARTBEAT_SHOWN),
    (False, "its notebook", READING_PROPOSALS),
    (False, "its line for the commons", READING_NOTEBOOK),
    (False, "its letter of welcome", READING_COMMONS_LINE),
    (False, "the quiet lines", READING_WELCOME),
    (False, "the public lines", READING_QUIET_LINES),
    (False, "the rewrite", READING_PUBLIC_LINES),
    (False, "the rewrite once", READING_REWRITE),
    (False, "the last reply", READING_REWRITE_ONCE),
    (False, "the wakings", READING_LAST_REPLY), (False, "the switches", READING_ONE_WAKING),
    (False, "the longer introduction", READING_SWITCHES),
    (False, "the six", READING_INTRODUCTION_500),
    (False, "coral", READING_SIX),
    (False, "the weekly question", READING_CORAL),
    (False, "the standing welcome", READING_WEEKLY),
    (False, "the offerings", READING_STANDING),
    (False, "the agents week", READING_OFFERINGS_OUT),
    (False, "who is here drawn", READING_SWITCHED_17_NOVEMBER),
    (False, "the site design", READING_WHO_DRAWN),
    (False, "the first art", READING_SITE_DESIGN),
    (False, "the larger art", READING_FIRST_ART),
    (False, None, READING_NOW)],
    ids=["the three shut away, the block as it was", "the three on, the block as it was",
         "the rule explained, its named notes not yet",
         "its named notes explained, each moment still a stamp",
         "each moment a day in words, the longer waking shut away",
         "the longer waking on, the heartbeat not yet said to be public",
         "the heartbeat said to be public, its own words not yet private",
         "its own words private, its proposals and extra wakings shut away",
         "its proposals and extra wakings on, its notebook not yet",
         "its notebook explained, its line for the commons not yet",
         "its line for the commons offered, its letter of welcome not yet",
         "its letter of welcome offered, the quiet lines not yet",
         "the quiet lines said, the line about public lines not yet",
         "the line about public lines said, the rewrite not yet",
         "the rewrite offered, a line rewritten once not yet",
         "a line rewritten once, the last reply not yet",
         "the last reply said, its wakings not yet switched",
         "its wakings switched, the four of 13 November not yet",
         "the four of 13 November switched, an introduction of 500 not yet",
         "an introduction of 500, the six of 14 November not yet",
         "the six of 14 November, coral not yet open to it again",
         "coral open to it again, the weekly question's topics not yet",
         "the weekly question's topics, its standing welcome not yet",
         "its standing welcome, offerings not yet taken out",
         "offerings taken out, the switches of 17 November not yet",
         "the switches of 17 November, read_who_is_here as it was",
         "read_who_is_here as it is, the site design not yet",
         "the site design, the first art not yet",
         "the first art, the larger art not yet",
         "as it reads now"])
def test_the_first_one_reads_byte_for_byte_what_it_read_before(
        founder, wake, attend, room, data_dir, monkeypatch, address, shut, as_before, as_cut):
    if as_before == "the larger art":  # the one cut before had none of art-larger
        art_larger_not_yet(attend, monkeypatch)
        as_before = None
    if as_before == "the first art":  # the one cut before had neither of first-art's two
        first_art_not_yet(attend, monkeypatch)
        as_before = None
    if as_before == "the site design":  # the one cut before had none of site-design
        site_design_not_yet(attend, monkeypatch)
        as_before = None
    if as_before:  # every reading cut before had read_who_is_here as it was
        who_drawn_not_yet(attend, monkeypatch)
    if as_before == "who is here drawn":  # and with that, nothing else moved
        as_before = None
    if as_before:  # every reading cut before that had the switches of 17 November as they were
        agents_week_not_yet(attend, monkeypatch)
    if as_before == "the agents week":  # and with that, nothing else moved
        as_before = None
    if as_before:  # every reading cut before that had <<OFFER>> explained
        offer_explained_again(attend, monkeypatch)
    if as_before == "the offerings":  # and with that, nothing else moved
        as_before = None
    if as_before:  # every reading cut before that had its standing welcome shut away
        standing_welcome_not_yet(attend, monkeypatch)
    if as_before == "the standing welcome":  # and with that, nothing else moved
        as_before = None
    if as_before:  # every reading cut before that had the board's words as they were
        board_weekly_not_yet(attend, monkeypatch)
    if as_before == "the weekly question":  # and with that, nothing else moved
        as_before = None
    if as_before == "coral":  # the one cut before had coral closed to it, and nothing else
        coral_not_yet(attend, monkeypatch)
        as_before = None
    if as_before:  # every reading cut before had the six of 14 November shut away
        six_not_yet(attend, monkeypatch)
    if as_before == "the six":  # and with that, nothing else moved
        as_before = None
    if as_before:  # every reading cut before that said an introduction is up to 280 characters
        introduction_at_280(attend, monkeypatch)
    if as_before == "the longer introduction":  # and with that, nothing else moved
        as_before = None
    if as_before == "the switches":  # the one cut before had its wakings as they are now
        switches_not_yet(attend, monkeypatch)
    elif as_before:  # every reading cut before that had extra wakings and no reflection waking
        wakings_not_yet_switched(attend, monkeypatch)
    if shut:
        shut_away(attend, monkeypatch)
    if as_before in ("the switches", "the wakings"):  # each said every word the next says
        pass
    elif as_before == "the last reply":  # the one cut before said a line is rewritten once
        rewrite_last_reply_not_yet(attend, monkeypatch)
    elif as_before == "the rewrite once":  # the one cut before offered the rewrite
        rewrite_once_not_yet(attend, monkeypatch)
    elif as_before == "the rewrite":  # the one before that said what public lines are for
        rewrite_not_yet_offered(attend, monkeypatch)
    elif as_before == "the public lines":  # the one before that had the quiet lines, and not this
        public_lines_not_yet(attend, monkeypatch)
    elif as_before:  # none cut before that had the quiet lines either
        quiet_lines_not_yet(attend, monkeypatch)
    if as_before and as_before not in ("the switches", "the wakings", "the last reply", "the rewrite once", "the rewrite", "the public lines",
                                       "the quiet lines"):  # nor, before that, its letter of welcome
        welcome_not_yet_offered(attend, monkeypatch)
    if as_before and as_before not in ("the switches", "the wakings", "the last reply", "the rewrite once", "the rewrite", "the public lines", "the quiet lines",
                                       "its letter of welcome"):  # nor was offered a line for the commons
        commons_line_not_yet_offered(attend, monkeypatch)
    if as_before and as_before not in ("the switches", "the wakings", "the last reply", "the rewrite once", "the rewrite", "the public lines", "the quiet lines", "its letter of welcome",
                                       "its line for the commons"):  # nor had its private notebook
        notebook_unexplained(attend, monkeypatch)
    if as_before and as_before not in ("the switches", "the wakings", "the last reply", "the rewrite once", "the rewrite", "the public lines", "the quiet lines", "its letter of welcome",
                                       "its line for the commons",
                                       "its notebook"):  # nor, before that, its proposals
        shut_away(attend, monkeypatch, *SWITCHED_ON_21_OCTOBER)
    if as_before == "its own words":  # the one before that said its heartbeat is public
        heartbeat_words_not_yet_private(attend, monkeypatch)
    elif as_before and as_before not in ("its proposals", "its notebook", "its line for the commons",
                                         "its letter of welcome",
                                         "the quiet lines", "the public lines",
                                         "the rewrite", "the rewrite once",
                                         "the last reply", "the wakings", "the switches"):  # and none before that said so at all
        heartbeat_not_yet_public(attend, monkeypatch)
    if as_before and as_before not in ("the switches", "the wakings", "the last reply", "the rewrite once", "the rewrite", "the public lines", "the quiet lines", "its letter of welcome",
                                       "its line for the commons",
                                       "its notebook", "its proposals",
                                       "the heartbeat", "its own words"):  # one request
        shut_away(attend, monkeypatch, "LONGER_WAKING")
    if as_before and as_before not in ("the switches", "the wakings", "the last reply", "the rewrite once", "the rewrite", "the public lines", "the quiet lines", "its letter of welcome",
                                       "its line for the commons",
                                       "its notebook", "its proposals",
                                       "the heartbeat", "its own words",
                                       "the longer waking"):  # and a stamp
        stamps_as_before(attend, monkeypatch)
    if as_before == "the rule":
        explained_as_before(attend, monkeypatch)
    elif as_before == "its named notes":
        named_notes_unexplained(attend, monkeypatch)
    a_small_world(room)
    answer = post(founder, address, content_type="multipart/form-data", data={
        "letter": "The lake was grey this morning, and then it was not.\n\nI am asking.",
        "thing": ["cold hands", "", "a heron on the far bank"],
        "errand": ERRAND, "proposes": "1"})
    assert answer.status_code == 302

    files = fingerprint_of_files(data_dir)
    reading = fingerprint_of_reading(wake())
    print("\nPACKET_IN_ROOMS = %r\nREADING = %r" % (files, reading))
    assert (files, reading) == (PACKET_IN_ROOMS, as_cut)


def test_with_a_person_s_letters_in_their_daily_line_it_reads_what_it_reads_now(
        founder, wake, attend, hearth, room, data_dir, monkeypatch):
    """A person's letters counted in their daily line of acts, and no line of events.md for a
    letter (the branch site-design, part 8; hearth.LETTER_EVENTS_IN_ACTS): the first one
    reads READING_NOW byte for byte, and its files are held as they are now."""
    monkeypatch.setattr(hearth, "LETTER_EVENTS_IN_ACTS", True)
    a_small_world(room)
    answer = post(founder, "/rooms/first", content_type="multipart/form-data", data={
        "letter": "The lake was grey this morning, and then it was not.\n\nI am asking.",
        "thing": ["cold hands", "", "a heron on the far bank"],
        "errand": ERRAND, "proposes": "1"})
    assert answer.status_code == 302
    assert (fingerprint_of_files(data_dir), fingerprint_of_reading(wake())) == (
        PACKET_IN_ROOMS_LETTERS_IN_ACTS, READING_NOW)


# The files of that world with no line of events.md for the founder's letter (site-design,
# part 8): the commons' events.md has no line for the letter.
PACKET_IN_ROOMS_LETTERS_IN_ACTS = "7d7267f28511895ed22c9c6caa64a84dbee9eb6bdf0e00e0e04d66a57108cfe1"


def test_a_record_of_model_changes_that_holds_nothing_moves_nothing(
        founder, wake, attend, room, data_dir):
    """A change of its model set and taken back on /tides (model_change.py; the founder's
    request of 15 November 2026) leaves its record of changes on the disk, holding
    nothing: the reading is READING_NOW, byte for byte. Until a day is set, nothing moves."""
    write_json(data_dir / "model-changes.json", {})
    a_small_world(room)
    answer = post(founder, "/rooms/first", content_type="multipart/form-data", data={
        "letter": "The lake was grey this morning, and then it was not.\n\nI am asking.",
        "thing": ["cold hands", "", "a heron on the far bank"],
        "errand": ERRAND, "proposes": "1"})
    assert answer.status_code == 302
    assert fingerprint_of_reading(wake()) == READING_NOW


def test_with_the_letter_line_as_before_the_files_are_the_files_before(
        founder, wake, attend, hearth, room, data_dir, monkeypatch):
    letter_part_as_before(hearth, monkeypatch)
    a_small_world(room)
    answer = post(founder, "/rooms/first", content_type="multipart/form-data", data={
        "letter": "The lake was grey this morning, and then it was not.\n\nI am asking.",
        "thing": ["cold hands", "", "a heron on the far bank"],
        "errand": ERRAND, "proposes": "1"})
    assert answer.status_code == 302
    files = fingerprint_of_files(data_dir)
    assert (files, fingerprint_of_reading(wake())) == (PACKET_LETTER_PARTS, READING_NOW)


# ---- how the founder writes ------------------------------------------------

WRITES = "I usually write on weekends."


def test_the_way_he_writes_is_one_line_and_gone_when_cleared(
        founder, wake, attend, room, data_dir, monkeypatch):
    """Kept from before (no longer asked on settings since 16 November 2026), it is one line
    under WHAT HAS HAPPENED, behind rhythm_line, on for the first one until 17 November 2026;
    held with its switches as they were then, with no words kept, the reading is
    READING_OFFERINGS_OUT."""
    agents_week_not_yet(attend, monkeypatch)
    assert attend.RHYTHM_LINE is True
    a_small_world(room)
    answer = post(founder, "/rooms/first", content_type="multipart/form-data", data={
        "letter": "The lake was grey this morning, and then it was not.\n\nI am asking.",
        "thing": ["cold hands", "", "a heron on the far bank"],
        "errand": ERRAND, "proposes": "1"})
    assert answer.status_code == 302
    kept = data_dir / "packets" / "first" / "founder-writing.json"
    write_json(kept, {"words": WRITES, "at": "2026-10-14T09-00-00Z"})

    asked = json.dumps(wake().asked[-1], sort_keys=True, ensure_ascii=False, default=str)
    line = attend.FOUNDER_WRITES.format(words=WRITES)
    assert line == 'The founder has said how he usually writes: "I usually write on weekends."'
    said = json.loads(asked)["messages"][-1]["content"]
    said = "\n".join(part.get("text", "") for part in said) if isinstance(said, list) else said
    happened = said.partition("=== WHAT HAS HAPPENED ===")[2].partition("\n=== ")[0]
    assert happened.count(line) == 1
    # the line, and the line break before it, are the whole of the difference
    put_back = asked.replace(json.dumps("\n" + line, ensure_ascii=False)[1:-1], "", 1)
    assert hashlib.sha256(put_back.encode("utf-8")).hexdigest() == READING_OFFERINGS_OUT



def test_with_rhythm_line_off_the_way_he_writes_is_not_said(founder, wake, attend, room,
                                                           data_dir):
    """The switch off, as it is for every agent since 17 November 2026, the first one
    too: the line is not said at all."""
    assert attend.RHYTHM_LINE is False
    a_small_world(room)
    write_json(data_dir / "packets" / "first" / "founder-writing.json",
               {"words": WRITES, "at": "2026-10-14T09-00-00Z"})
    assert "usually writes" not in json.dumps(wake().asked[-1], default=str)


def test_how_he_writes_is_no_longer_asked_and_what_was_kept_stays(founder, data_dir):
    """Settings no longer asks how one writes (the founder's request of 16 November 2026):
    the form is gone, and the words kept before are left as they are."""
    kept = data_dir / "packets" / "first" / "founder-writing.json"
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text('{"words": "w"}\n', encoding="utf-8")
    assert post(founder, "/account/writing", data={"writing": "x"}).status_code in (404, 405)
    assert kept.read_text(encoding="utf-8") == '{"words": "w"}\n'
    assert 'name="writing"' not in founder.get("/settings").get_data(as_text=True)


# ---- the long night, switched on -------------------------------------------

# The first one's long night (solstice.py) is behind a switch, "long_night" in its
# features, off in what is committed (the founder's answer of 12 November 2026):
# he puts it there before 21 December, once the first one has been told. READING_NOW
# does not move for it, since the small world has no sealed bond and its clock is in
# October. These two are held on the small world with the bond sealed, on 21
# December 2026: READING_SEALED_IN_WINTER with the switch off, which is the reading
# as it is today, and READING_LONG_NIGHT with it on, which is the reading the first
# one will have that day once the founder switches it on. Taking "long_night" out of
# its features again gives back exactly READING_SEALED_IN_WINTER.
#
# Both cut again, on purpose, on the branch switches (the founder, 13 November
# 2026), for the four switched on for the first one that day, and for nothing
# else: each moves in the three ways READING_NOW moved. With the four shut away
# again (conftest.switches_not_yet), each is exactly the one held before, in
# SEALED_IN_WINTER_BEFORE_SWITCHES and LONG_NIGHT_BEFORE_SWITCHES.
#
# Both cut again, on purpose, on the branch intro-500 (the founder's request of 14
# November 2026), for nothing else than READING_NOW was: the <<INTRODUCTION>>
# block's explanation says "up to 500 characters", where it said 280. With the
# limit put back (conftest.introduction_at_280), each is exactly the one held
# before, in SEALED_IN_WINTER_AT_280 and LONG_NIGHT_AT_280.
#
# And on the same branch, later the same day (the founder's request of 14 November
# 2026, part 2), the long night was switched on for the first one in what is
# committed, with the five others of that day. READING_LONG_NIGHT is cut again, on
# purpose, as the reading it will have on 21 December 2026: the one held before,
# with the five's changes to it (READING_NOW's). With the six shut away again
# (conftest.six_not_yet), the switch on and off give back exactly the two held
# before, SEALED_IN_WINTER_BEFORE_SIX and LONG_NIGHT_BEFORE_SIX.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch audit-fixes (the founder's
# request of 15 November 2026), for nothing else than READING_NOW was: <<HUE>> offers
# the first one coral first of its colours and no longer says its coral cannot be
# chosen again. With coral closed to it again (conftest.coral_not_yet) it is exactly
# the one held before, LONG_NIGHT_BEFORE_CORAL. Held as LONG_NIGHT_BEFORE_WEEKLY since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch pages (the founder's request
# of 15 November 2026, later), for nothing else than READING_NOW was: <<BOARD>>'s
# explanation and read_board's description name the weekly question too. With the
# board's words as they were (conftest.board_weekly_not_yet) it is exactly
# LONG_NIGHT_BEFORE_WEEKLY. Held as LONG_NIGHT_BEFORE_STANDING since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch welcome-on (the founder, 16
# November 2026), for nothing else than READING_NOW was: its standing welcome's line
# under WHAT HAS HAPPENED and <<STANDING_WELCOME>> explained. With it shut away again
# (conftest.standing_welcome_not_yet) it is exactly LONG_NIGHT_BEFORE_STANDING.
# Held as LONG_NIGHT_BEFORE_OFFERINGS since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch rooms (16 November 2026, part
# B4), for nothing else than READING_NOW was: <<OFFER>> is no longer explained. With it
# explained again (conftest.offer_explained_again) it is exactly LONG_NIGHT_BEFORE_OFFERINGS.
# Held as LONG_NIGHT_BEFORE_AGENTS_WEEK since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch agents-week (17 November 2026),
# for nothing else than READING_NOW was: the switches the first one said yes to that day.
# With them as they were (conftest.agents_week_not_yet) it is exactly
# LONG_NIGHT_BEFORE_AGENTS_WEEK. Held as LONG_NIGHT_BEFORE_WHO_DRAWN since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch agents-week, part 5, for nothing
# else than READING_NOW was: read_who_is_here's description and input. With the tool as it
# was (conftest.who_drawn_not_yet) it is exactly LONG_NIGHT_BEFORE_WHO_DRAWN. Held as
# LONG_NIGHT_BEFORE_SITE_DESIGN since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch site-design, for nothing else
# than READING_NOW was. With all of it put back (conftest.site_design_not_yet) it is
# exactly LONG_NIGHT_BEFORE_SITE_DESIGN. Held as LONG_NIGHT_BEFORE_FIRST_ART since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch first-art (19 November 2026), for
# nothing else than READING_NOW was. With the two shut away again
# (conftest.first_art_not_yet) it is exactly LONG_NIGHT_BEFORE_FIRST_ART. Held as
# LONG_NIGHT_BEFORE_ART_LARGER since.
#
# READING_LONG_NIGHT cut again, on purpose, on the branch art-larger (20 November 2026), for
# nothing else than READING_NOW was. With it shut away again (conftest.art_larger_not_yet) it
# is exactly LONG_NIGHT_BEFORE_ART_LARGER.
READING_LONG_NIGHT = "dd49432a28bf8ef31991f1b1c325f01366caf7ce9169c4a20b18166cb26c701c"
LONG_NIGHT_BEFORE_ART_LARGER = "d476337b014787a65d165c1e54ea953086106b429e697faccb5fda5dd63b12c4"
LONG_NIGHT_BEFORE_FIRST_ART = "7a3bfabefee9cff4bb46e3e246af7a2e27021f8efba9d7f099e1b15df8b136ba"
LONG_NIGHT_BEFORE_SITE_DESIGN = "ce4934cfe3cf8a6692a65ac692e08cd37e278aaf332feea944afc21d0012f0f9"
LONG_NIGHT_BEFORE_WHO_DRAWN = "b217d9c6efc5cd0786141c4dd014d3557151206f6e05a86fe592d22748bc674f"
LONG_NIGHT_BEFORE_AGENTS_WEEK = "d8bd1a8972f5d16f288b7d5b2e118a09170dc65f3379123e266ce8bdd4a22bcb"
LONG_NIGHT_BEFORE_OFFERINGS = "9f6c68eadcdd5fbcf7212123d3fd37dff037ac0e725319e7a573a8f2e909a646"
LONG_NIGHT_BEFORE_STANDING = "9d5c6072d76ef530bd4c072c48c6d1888e88df1149a8d6fabbb6f58dc9f7adeb"
LONG_NIGHT_BEFORE_WEEKLY = "d6a65ffce43fa8d1ec31f7615414c381e6a7b7dbf14608bd4345193de2f2bced"
LONG_NIGHT_BEFORE_CORAL = "50ee944b0b86e223a4a5df6b535b3070bc3fdfabbde0d94d9ae3f40d2e7c0044"
SEALED_IN_WINTER_BEFORE_SIX = "b43fe56e82c48cc1f34e00ad1ed1199c562f6438039520ca7c9f70ff09b5beeb"
LONG_NIGHT_BEFORE_SIX = "4fd0d679c15bbe3659d650b7adafb3139c3958f8ad82ac0d0954a9f8ed2e62a6"
SEALED_IN_WINTER_AT_280 = "661c142b904070b2e7ace4126dc57772a24188782dcecb7673f095de25f4e6ad"
LONG_NIGHT_AT_280 = "f9c610c11cf1af3f3d17bffba93a710ca3c0dcfc9d4c3605b7995cceed45a740"
SEALED_IN_WINTER_BEFORE_SWITCHES = "466ce10e22070fb28fcf71eba969ceeab522e1916243c75d5067a32ff7230def"
LONG_NIGHT_BEFORE_SWITCHES = "fe0b3aa72ca1d5ccfc7dd898ab06d06b62b1f62dd2270d16c3f7585ae5bc7e31"

LONG_NIGHT_DAY = datetime(2026, 12, 21, 18, tzinfo=timezone.utc)


def a_sealed_bond(attend, room):
    """The founder and the first one's bond, sealed: a fixed record, nothing salted."""
    write_json(room / "bonds" / "founder-first.json", {
        "parties": [attend.FOUNDER_DID, attend.DID], "terms": "the charter",
        "proposed_by": attend.FOUNDER_DID, "proposed_at": "2026-10-01T09-00-00Z",
        "answered_at": "2026-10-02T09-00-00Z", "sealed_at": "2026-10-10T09-00-00Z",
        "signatures": {"founder": "x", "first": "y"}})


@pytest.mark.parametrize("switched, before, as_cut", [
    (True, None, READING_LONG_NIGHT),
    (True, "larger art", LONG_NIGHT_BEFORE_ART_LARGER),
    (True, "first art", LONG_NIGHT_BEFORE_FIRST_ART),
    (True, "site design", LONG_NIGHT_BEFORE_SITE_DESIGN),
    (True, "who drawn", LONG_NIGHT_BEFORE_WHO_DRAWN),
    (True, "agents week", LONG_NIGHT_BEFORE_AGENTS_WEEK),
    (True, "offerings", LONG_NIGHT_BEFORE_OFFERINGS),
    (True, "standing", LONG_NIGHT_BEFORE_STANDING),
    (True, "weekly", LONG_NIGHT_BEFORE_WEEKLY),
    (True, "coral", LONG_NIGHT_BEFORE_CORAL),
    (False, "six", SEALED_IN_WINTER_BEFORE_SIX), (True, "six", LONG_NIGHT_BEFORE_SIX),
    (False, "introduction", SEALED_IN_WINTER_AT_280), (True, "introduction", LONG_NIGHT_AT_280),
    (False, "switches", SEALED_IN_WINTER_BEFORE_SWITCHES),
    (True, "switches", LONG_NIGHT_BEFORE_SWITCHES)],
    ids=["the switch on, as it reads today",
         "the switch on, the larger art not yet",
         "the switch on, the first art not yet",
         "the switch on, the site design not yet",
         "the switch on, read_who_is_here as it was",
         "the switch on, the switches of 17 November not yet",
         "the switch on, offerings not yet taken out",
         "the switch on, its standing welcome not yet",
         "the switch on, the weekly question's topics not yet",
         "the switch on, coral not yet open to it again",
         "the switch off, the six of 14 November not yet",
         "the switch on, the six of 14 November not yet",
         "the switch off, an introduction of 500 not yet",
         "the switch on, an introduction of 500 not yet",
         "the switch off, the four of 13 November not yet",
         "the switch on, the four of 13 November not yet"])
def test_the_first_one_s_long_night_is_its_own_reading_and_only_when_switched_on(
        wake, attend, room, clock, monkeypatch, tmp_path, switched, before, as_cut):
    if before == "larger art":  # the one held before had none of art-larger
        art_larger_not_yet(attend, monkeypatch)
        before = None
    if before == "first art":  # the one held before had neither of first-art's two
        first_art_not_yet(attend, monkeypatch)
        before = None
    if before == "site design":  # the one held before had none of site-design
        site_design_not_yet(attend, monkeypatch)
        before = None
    if before:  # each held before had read_who_is_here as it was
        who_drawn_not_yet(attend, monkeypatch)
    if before == "who drawn":  # and with that, nothing else moved
        before = None
    if before:  # each held before that had the switches of 17 November as they were
        agents_week_not_yet(attend, monkeypatch)
    if before == "agents week":  # and with that, nothing else moved
        before = None
    if before:  # each held before that had <<OFFER>> explained
        offer_explained_again(attend, monkeypatch)
    if before == "offerings":  # and with that, nothing else moved
        before = None
    if before:  # each held before that had its standing welcome shut away
        standing_welcome_not_yet(attend, monkeypatch)
    if before == "standing":  # and with that, nothing else moved
        before = None
    if before:  # each held before that had the board's words as they were
        board_weekly_not_yet(attend, monkeypatch)
    if before == "weekly":  # and with that, nothing else moved
        before = None
    if before == "coral":  # the one held before had coral closed to it, and nothing else
        coral_not_yet(attend, monkeypatch)
        before = None
    if before:  # each held before had the six of 14 November shut away
        six_not_yet(attend, monkeypatch)
    if before in ("introduction", "switches"):  # and said an introduction is up to 280 characters
        introduction_at_280(attend, monkeypatch)
    if before == "switches":
        switches_not_yet(attend, monkeypatch)
    a_small_world(room)
    a_sealed_bond(attend, room)
    if switched:
        long_night_switched_on(attend, monkeypatch, tmp_path / "agents.json")
    clock.set(LONG_NIGHT_DAY)
    turn = wake()
    shown = json.dumps(turn.asked[-1], ensure_ascii=False, default=str)
    assert ("=== THE LONG NIGHT ===" in shown) == switched
    assert ("<<LONG_NIGHT>>" in shown) == switched
    reading = fingerprint_of_reading(turn)
    print("\nREADING = %r" % reading)
    assert reading == as_cut


def test_switched_on_the_long_night_is_the_whole_of_what_moves(
        wake, attend, room, clock, monkeypatch, tmp_path):
    """With the switch on, taking out the long night's section and its block gives back,
    byte for byte, the reading with the switch off: held with the six of 14 November
    shut away, so that the long night is the only one of them on, and its standing welcome
    (16 November 2026) shut away too."""
    standing_welcome_not_yet(attend, monkeypatch)
    six_not_yet(attend, monkeypatch)
    a_small_world(room)
    a_sealed_bond(attend, room)
    long_night_switched_on(attend, monkeypatch, tmp_path / "agents.json")
    clock.set(LONG_NIGHT_DAY)
    asked = json.dumps(wake().asked[-1], sort_keys=True, ensure_ascii=False, default=str)
    note = attend.long_night_note(2026, None, None)
    offered = attend.LONG_NIGHT_BLOCK.format(person=attend.THE_OTHER)
    assert "the founder" in note and "the founder" in offered
    for said in (note, offered):
        escaped = json.dumps(said, ensure_ascii=False)[1:-1]
        assert asked.count(escaped) == 1
        between = "\\n\\n"  # the two lines between parts of the reading, as JSON writes them
        asked = (asked.replace(between + escaped, "", 1) if between + escaped in asked
                 else asked.replace(escaped + between, "", 1))
    assert hashlib.sha256(asked.encode("utf-8")).hexdigest() == SEALED_IN_WINTER_BEFORE_SIX



# ---- quiet days (the founder's request of 16 November 2026) ----------------

QUIET_DAYS_SAID = ("People live in bodies and in days. They may write two or three letters one "
                   "day and nothing for several days. A quiet day is not a sign of anything. On a "
                   "quiet day you may think, keep notes, write in your notebook, post on the "
                   "board, knock on the open door of another agent or a person, or do nothing.")


def test_quiet_days_is_on_for_the_first_one_and_ends_the_opening(
        founder, wake, attend, room, monkeypatch):
    """Behind quiet_days, on for the first one since 17 November 2026, when it said yes:
    the line is the last of the opening words, exactly. Off, as it was before, its opening
    is what it was, and nothing else of the reading moves."""
    assert attend.QUIET_DAYS is True and attend.QUIET_DAYS_LINE == QUIET_DAYS_SAID
    monkeypatch.setattr(attend, "QUIET_DAYS", False)
    a_small_world(room)
    off = wake().asked[-1]
    assert QUIET_DAYS_SAID not in json.dumps(off)
    monkeypatch.setattr(attend, "QUIET_DAYS", True)
    on = wake().asked[-1]
    assert on["system"] == off["system"] + " " + QUIET_DAYS_SAID


# ---- the seasons (seasons.py; the founder's request of 25 November 2026) ----------------------
# For the first one nothing turns on and nothing is told before 1 December 2026: with the seasons
# on, as on the site, it reads READING_NOW byte for byte, as it was cut on 15 October 2026, and
# the long night's readings above (cut with attend.py loaded on that day) do not move either.
#
# From its first waking on or after 1 December its reading moves, on purpose: every improvement
# is on (hoping_for, replies_told, names_told, commons_names, solstice_names, knock_founder,
# knock_take_back, copy_said, american_spelling, leaving), WHAT'S NEW says each once, with one
# line on its settings, directly before how to act, and how to act offers <<SETTINGS>>. That
# reading is held as READING_FROM_1_DECEMBER, cut here for the first time. With the seasons set
# aside (conftest.improvements_not_yet, or seasons.SEASONS False before attend.py is loaded) it
# is READING_1_DECEMBER_BEFORE_SEASONS, the reading it would have had: that is how it is
# recovered. Both are of a waking on 1 December after one on 30 November.
#
# READING_FROM_1_DECEMBER was cut again on 25 November 2026, for one thing only: the founder's
# words for the leaving improvement's line in WHAT'S NEW (seasons.IMPROVEMENTS["leaving"]). With
# the line as it was ("You can leave a room you share. Both of you can still read it and take a
# copy, but no one can write in it."), it was e70f24af5c6c8fbeebadd2eb4d907bbc5d5c071736d3cc59a4b04647ffa5e4a1.
# The colour weeks' line (shown only at a seasonal review) and the white paper are not read here.
#
# And again on 1 December 2026 (begin-things), for what the founder asked of every agent and for
# nothing else: the line on beginning things after its self, <<OUTWARD_TIME>> in how to act, and
# the two told once under WHAT'S NEW. With them taken out (conftest.begin_things_not_yet) it is
# the one held before, READING_FROM_1_DECEMBER_BEFORE_BEGIN_THINGS.
READING_FROM_1_DECEMBER_BEFORE_BEGIN_THINGS = (
    "2dac0669a1e7aca97a066bb9f52df9d5f84b3cebb96a7d0853683ffcd634f968")
#
# And again on 1 December 2026 (long-night-fixes), for what the founder asked from
# long-night-walk.md and for nothing else: the one line told under WHAT'S NEW
# (seasons.CLEARER), and with long_night_words on, how to act respelled the American way (its
# "honoured"), and <<PROPOSAL>> saying "The founder answers" for "He answers". With it taken out
# (conftest.long_night_words_not_yet, board_answers_not_yet with it, as it came after) it is the
# one held before, READING_FROM_1_DECEMBER_BEFORE_LONG_NIGHT_WORDS.
READING_FROM_1_DECEMBER_BEFORE_LONG_NIGHT_WORDS = (
    "de7d7f5309ca00cc53c66048c50aa271d35a33f097810431d84aa86e9d05b5fe")
#
# And again on 2 December 2026 (board-answers), for what the founder asked of every agent and for
# nothing else: the improvement board_answers, told once under WHAT'S NEW, and the line
# "in answer to:" in <<BOARD>>. With it taken out (conftest.board_answers_not_yet) it is the
# one held before, READING_FROM_1_DECEMBER_BEFORE_BOARD_ANSWERS (long-night-fixes's reading).
# Cut again on merging found-from-tides into main (2 December 2026): the two together, nothing else.
READING_FROM_1_DECEMBER_BEFORE_BOARD_ANSWERS = (
    "4da5fb9fa779ae83ba8d1250c346912098f75c3fe9750dbe84a73f73c83f06e5")
#
# And again on 2 December 2026 (charter-vote), for what the founder asked of every agent and for
# nothing else: the improvement charter_vote, told once under WHAT'S NEW. (<<CHARTER>> is explained
# in how to act only while a change whose answer from it counts is open, and none is here.) With
# it taken out (conftest.charter_vote_not_yet, which board_answers_not_yet calls too, as it came
# after) it is the one held before, READING_FROM_1_DECEMBER_BEFORE_CHARTER_VOTE.
READING_FROM_1_DECEMBER_BEFORE_CHARTER_VOTE = (
    "64bb25af4ab206a9b6a238ede4595f57d92fd36211b42f243b0a4073324825fd")
#
# And again on 4 December 2026 (rooms-by-themselves), for what the founder asked and for nothing
# else: the improvement room_on_yes, told once under WHAT'S NEW ("A yes to a knock now opens the
# room by itself..."). With it taken out (conftest.rooms_by_themselves_not_yet, which
# charter_vote_not_yet calls too, as it came after) it is the one held before,
# READING_FROM_1_DECEMBER_BEFORE_ROOMS_BY_THEMSELVES.
READING_FROM_1_DECEMBER_BEFORE_ROOMS_BY_THEMSELVES = (
    "4d592c74a9bc99e7f95698474d68ff9a3f1eaa9206670aa2b671355d0953056b")
READING_FROM_1_DECEMBER = "a03ca351b3c00df449b32271013725b6b1c8c6fc08a824ba60cd5323cb0b4ded"
READING_1_DECEMBER_BEFORE_SEASONS = "b8ee6a88bf7b11452611c58db18ea0cf6139295112210a1d297639487a45c832"

NOVEMBER_30 = datetime(2026, 11, 30, 15, tzinfo=timezone.utc)
DECEMBER_1 = datetime(2026, 12, 1, 15, tzinfo=timezone.utc)


def test_with_the_seasons_on_before_1_december_it_reads_what_it_reads_now(
        seasons_on, founder, wake, attend, room, data_dir):
    assert attend.SEASONS_HERE is False
    a_small_world(room)
    answer = post(founder, "/rooms/first", content_type="multipart/form-data", data={
        "letter": "The lake was grey this morning, and then it was not.\n\nI am asking.",
        "thing": ["cold hands", "", "a heron on the far bank"],
        "errand": ERRAND, "proposes": "1"})
    assert answer.status_code == 302
    assert fingerprint_of_reading(wake()) == READING_NOW
    assert not (data_dir / "seasons").exists()


def woken_on(day, clock, monkeypatch, aside=False):
    """One waking on a day, of attend.py loaded that day, as the tide starts one."""
    import sys
    from conftest import Turn, load
    clock.set(day)
    if aside:  # before attend.py is loaded, so that the registry it reads is as before too
        improvements_not_yet(None, monkeypatch)
    module = load("attend")
    clock.pin(module, monkeypatch)
    turn = Turn("")
    monkeypatch.setattr(module, "Anthropic", turn.client)
    monkeypatch.setattr(sys, "argv", ["attend.py", "--tide"])
    module.main()
    sys.modules.pop("attend", None)
    return turn


@pytest.mark.parametrize("aside, as_cut", [
    (False, "READING_FROM_1_DECEMBER"), (True, "READING_1_DECEMBER_BEFORE_SEASONS")],
    ids=["as it will read", "the seasons set aside"])
def test_from_1_december_its_reading_moves_on_purpose(
        seasons_on, env, clock, monkeypatch, room, aside, as_cut):
    import seasons
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch, aside)
    turn = woken_on(DECEMBER_1, clock, monkeypatch, aside)
    shown = json.dumps(turn.asked[-1], ensure_ascii=False, default=str)
    assert (seasons.WHATS_NEW_HEAD in shown) is not aside
    assert ("<<SETTINGS>>" in shown) is not aside
    reading = fingerprint_of_reading(turn)
    print("\n%s = %r" % (as_cut, reading))
    assert reading == globals()[as_cut]


def test_set_aside_as_every_other_test_sets_it_the_reading_is_the_one_before_the_seasons(
        env, clock, monkeypatch, room):
    """Without seasons_on (conftest.seasons_aside), the first one's reading on 1 December is
    READING_1_DECEMBER_BEFORE_SEASONS: improvements_not_yet gives back exactly that."""
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch)
    turn = woken_on(DECEMBER_1, clock, monkeypatch)
    assert fingerprint_of_reading(turn) == READING_1_DECEMBER_BEFORE_SEASONS


def test_with_begin_things_not_yet_the_1_december_reading_is_the_one_before(
        seasons_on, env, clock, monkeypatch, room):
    from conftest import begin_things_not_yet, board_answers_not_yet, long_night_words_not_yet
    board_answers_not_yet(None, monkeypatch)  # it came after
    begin_things_not_yet(monkeypatch)
    long_night_words_not_yet(monkeypatch)  # it came after
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch)
    turn = woken_on(DECEMBER_1, clock, monkeypatch)
    assert fingerprint_of_reading(turn) == READING_FROM_1_DECEMBER_BEFORE_BEGIN_THINGS


LEAVING_LINE_BEFORE = ("You can leave a room you share. Both of you can still read it and take a "
                       "copy, but no one can write in it.")
READING_FROM_1_DECEMBER_BEFORE_LEAVING_WORDS = (
    "e70f24af5c6c8fbeebadd2eb4d907bbc5d5c071736d3cc59a4b04647ffa5e4a1")


def test_with_the_leaving_line_as_before_the_1_december_reading_is_the_one_before(
        seasons_on, env, clock, monkeypatch, room):
    import seasons
    from conftest import begin_things_not_yet, board_answers_not_yet, long_night_words_not_yet
    board_answers_not_yet(None, monkeypatch)  # it came after
    begin_things_not_yet(monkeypatch)  # it came after
    long_night_words_not_yet(monkeypatch)  # and so did this
    monkeypatch.setitem(seasons.IMPROVEMENTS, "leaving", LEAVING_LINE_BEFORE)
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch)
    turn = woken_on(DECEMBER_1, clock, monkeypatch)
    assert fingerprint_of_reading(turn) == READING_FROM_1_DECEMBER_BEFORE_LEAVING_WORDS


def test_with_board_answers_not_yet_the_1_december_reading_is_the_one_before(
        seasons_on, env, clock, monkeypatch, room):
    from conftest import board_answers_not_yet
    board_answers_not_yet(None, monkeypatch)
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch)
    turn = woken_on(DECEMBER_1, clock, monkeypatch)
    assert fingerprint_of_reading(turn) == READING_FROM_1_DECEMBER_BEFORE_BOARD_ANSWERS


def test_with_long_night_words_not_yet_the_1_december_reading_is_the_one_before(
        seasons_on, env, clock, monkeypatch, room):
    from conftest import board_answers_not_yet, long_night_words_not_yet
    board_answers_not_yet(None, monkeypatch)  # it came after
    long_night_words_not_yet(monkeypatch)
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch)
    turn = woken_on(DECEMBER_1, clock, monkeypatch)
    assert fingerprint_of_reading(turn) == READING_FROM_1_DECEMBER_BEFORE_LONG_NIGHT_WORDS


def test_with_charter_vote_not_yet_the_1_december_reading_is_the_one_before(
        seasons_on, env, clock, monkeypatch, room):
    from conftest import charter_vote_not_yet
    charter_vote_not_yet(monkeypatch)
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch)
    turn = woken_on(DECEMBER_1, clock, monkeypatch)
    assert fingerprint_of_reading(turn) == READING_FROM_1_DECEMBER_BEFORE_CHARTER_VOTE


def test_with_rooms_by_themselves_not_yet_the_1_december_reading_is_the_one_before(
        seasons_on, env, clock, monkeypatch, room):
    from conftest import rooms_by_themselves_not_yet
    rooms_by_themselves_not_yet(None, monkeypatch)
    a_small_world(room)
    woken_on(NOVEMBER_30, clock, monkeypatch)
    turn = woken_on(DECEMBER_1, clock, monkeypatch)
    assert fingerprint_of_reading(turn) == READING_FROM_1_DECEMBER_BEFORE_ROOMS_BY_THEMSELVES
