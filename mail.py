"""Email: the few short, plain messages the hearth sends a person, through Resend.

Every email is plain text, short, and carries no letter text: what each one says
is fixed here, and filled only with a link, a name or a date. The invitation has an
HTML part beside its plain one (the founder's request of 15 November 2026), saying
the same words: no image, nothing fetched from anywhere, no pixel, and no link but
the invitation's own, unwrapped. The digest of what is waiting has one too, as
plain (the branch email-digest, 22 November 2026; send_digest), with a board
topic's subject the only words in it not fixed here. Each is sent from
hello@tesserae.social and ends with the one line that says replies are not read,
added here, so no email can go without it. The links in them are built on the
hearth's own address, HEARTH_URL, and never on the address a request came in on,
so that no forged Host can make a link point anywhere else.

    outcome = send(kind, to, subject, text)    # "sent", "not configured", "not sent: ..."

send never raises: an email that cannot go says so in what it gives back and in
mail.log, and the page that asked for it goes on. mail.log, at the root of
DATA_DIR beside backup.log, holds one line for each email asked for - when, of
what kind, and what came of it - and never an address, a subject or a link. It
is in no copy and no backup.

The Resend key is read out of RESEND_API_KEY, a Fly secret, when an email is
sent, and is never written down. With no key nothing is built and nothing goes.

How an email goes is TRANSPORT, a function of the one message; the real one
posts it to Resend through post_to_resend. The tests put a fake in its place and
make post_to_resend refuse (tests/conftest.py), and take the key out of the
environment, so no test ever sends an email.
"""

import colorsys
import html
import json
import os
import re
import secrets
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent

HEARTH_URL = "https://hearth.tesserae.social"
SENDER = "Tesserae <hello@tesserae.social>"
FOOTER = "Replies to this address aren't read."
ENDPOINT = "https://api.resend.com/emails"
AGENT = "tesserae-hearth"  # Resend turns away a request that names no User-Agent
TIMEOUT = 10  # seconds

# A gentle ceiling across every kind, so that a new domain is not taken for a
# sender of too much; under Resend's own free 100 a day. Counted from mail.log,
# by the UTC day, so a deploy does not set it back to nothing.
MAIL_A_DAY = 50
# The emails telling a person something is waiting go only while fewer than this
# many emails of any kind have gone today, so that ten of the fifty are always
# kept for the links to confirm an address and to set a password (the founder,
# 9 November).
WAITING_A_DAY = 40

KEY = "RESEND_API_KEY"
LOG = "mail.log"

SENT = "sent"
NOT_CONFIGURED = "not configured"
NOT_SENT = "not sent: %s"
DAY_FULL = NOT_SENT % "the day's limit"

KIND = re.compile(r"[a-z][a-z-]{0,30}")
LINE_BREAK = re.compile(r"[\r\n]")

SENDING = threading.Lock()  # one email at a time, so the day's count is never passed

# The one opener the real transport uses; a test stubs it, and nothing else.
urlopen = urllib.request.urlopen


# ---------------------------------------------------------------- where


def log_path():
    """mail.log, under DATA_DIR as it stands when an email is asked for."""
    return Path(os.environ.get("DATA_DIR", REPO)) / LOG


def configured():
    """Whether there is a key to send with."""
    return bool(os.environ.get(KEY))


# ---------------------------------------------------------------- the real way


def post_to_resend(message, key):
    """Hand one message to Resend. "sent", or "not sent: ..." with no address in it."""
    sent = {"from": SENDER, "to": [message["to"]],
            "subject": message["subject"], "text": message["text"]}
    if message.get("html"):
        sent["html"] = message["html"]
    if message.get("headers"):
        sent["headers"] = dict(message["headers"])
    body = json.dumps(sent).encode("utf-8")
    request = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "User-Agent": AGENT,
        "Idempotency-Key": secrets.token_hex(16),
    })
    try:
        with urlopen(request, timeout=TIMEOUT) as answer:
            status = answer.status
    except urllib.error.HTTPError as refused:
        return NOT_SENT % ("refused (%d)" % refused.code)
    except (urllib.error.URLError, OSError, ValueError):
        return NOT_SENT % "unreachable"
    return SENT if 200 <= status < 300 else NOT_SENT % ("refused (%d)" % status)


def resend(message):
    """The real transport: the key read now, and nothing built without one."""
    key = os.environ.get(KEY)
    if not key:
        return NOT_CONFIGURED
    return post_to_resend(message, key)  # looked up now, so a stand-in is the one reached


TRANSPORT = resend


# ---------------------------------------------------------------- the log


def _stamp(now):
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sent_today(now):
    """How many emails went today, by the UTC day, as mail.log says."""
    day = _stamp(now)[:10]
    try:
        lines = log_path().read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return 0
    return sum(1 for line in lines
               if line.startswith(day) and line.endswith(" · " + SENT))


def note(kind, outcome, now):
    """One line in mail.log; nothing here may stop a page."""
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as log:
            log.write("%s · %s · %s\n" % (_stamp(now), kind, outcome))
    except OSError:
        pass


# ---------------------------------------------------------------- sending


def with_footer(text, footer=FOOTER):
    """The words of an email, with the line it ends with: FOOTER, unless another is given."""
    return text.rstrip() + "\n\n" + footer + "\n"


HEADER = re.compile(r"List-Unsubscribe")  # the only header an email here may add


def plain_headers(headers):
    """Headers as an email may carry them: only those HEADER allows, each a string on one
    line; None for anything else."""
    if headers is None:
        return {}
    if not isinstance(headers, dict):
        return None
    for name, value in headers.items():
        if (not isinstance(name, str) or not HEADER.fullmatch(name)
                or not isinstance(value, str) or LINE_BREAK.search(value)):
            return None
    return dict(headers)


def send(kind, to, subject, text, now=None, ceiling=None, html_part=None, headers=None,
         footer=FOOTER):
    """Send one plain email. Gives back what came of it, and never raises.

    Nothing goes once the day's count has reached the ceiling: MAIL_A_DAY, or a lower
    one asked for, never a higher. An HTML part, where one is given, goes beside the
    plain one and says the same; it carries its own last line. headers, where given, may
    be List-Unsubscribe alone (plain_headers). footer is the plain part's last line."""
    now = now or datetime.now(timezone.utc)
    if not isinstance(kind, str) or not KIND.fullmatch(kind):
        kind = "unnamed"
    if (not isinstance(to, str) or not to or LINE_BREAK.search(to)
            or not isinstance(subject, str) or LINE_BREAK.search(subject)
            or not isinstance(text, str)
            or not (html_part is None or isinstance(html_part, str))
            or not isinstance(footer, str)
            or plain_headers(headers) is None):
        outcome = NOT_SENT % "not a message"
        note(kind, outcome, now)
        return outcome
    message = {"to": to, "subject": subject, "text": with_footer(text, footer)}
    if html_part:
        message["html"] = html_part
    if headers:
        message["headers"] = plain_headers(headers)
    with SENDING:
        limit = MAIL_A_DAY if ceiling is None else min(ceiling, MAIL_A_DAY)
        if sent_today(now) >= limit:
            outcome = DAY_FULL
        else:
            try:
                outcome = TRANSPORT(message)
            except Exception:
                outcome = NOT_SENT % "something went wrong"
            if not isinstance(outcome, str):
                outcome = NOT_SENT % "something went wrong"
        note(kind, outcome, now)
    return outcome


# ---------------------------------------------------------------- the emails

# Each email, word for word (proposals/invitations-design.md, section 12).

CONFIRM = "confirm"
CONFIRM_SUBJECT = "Confirm your email address for Tesserae"
CONFIRM_TEXT = """Someone on Tesserae asked to use this address. To confirm it, open this link within a day:

{link}

If it wasn't you, ignore this email and nothing will change."""

CHANGING = "changing"
CHANGING_SUBJECT = "Your email address on Tesserae"
CHANGING_TEXT = ("The email address for your account on Tesserae is being changed. "
                 "If that wasn't you, sign in and change your password.")

IN_USE = "in-use"
IN_USE_SUBJECT = "Your email address on Tesserae"
IN_USE_TEXT = ("Someone asked to use this address on Tesserae, but an account here already "
               "uses it. Nothing has changed.")


def link(path):
    """A link to one of the hearth's pages, on the hearth's own address."""
    return HEARTH_URL + path


def send_confirm(to, token, now=None):
    return send(CONFIRM, to, CONFIRM_SUBJECT,
                CONFIRM_TEXT.format(link=link("/email/confirm/" + token)), now)


def send_changing(to, now=None):
    return send(CHANGING, to, CHANGING_SUBJECT, CHANGING_TEXT, now)


def send_in_use(to, now=None):
    return send(IN_USE, to, IN_USE_SUBJECT, IN_USE_TEXT, now)

RESET = "reset"
RESET_SUBJECT = "Choose a new password for Tesserae"
RESET_TEXT = """A new password was asked for the account on Tesserae that uses this address. Your name there is {name}. To choose one, open this link within an hour; it works once:

{link}

If you didn't ask, ignore this email; your password stays as it is."""

# The keeper's key is the founder's own, behind the founder's identity, and an
# email never cuts him a new one: what is sent him is the way to his twelve words.
RESET_KEEPER = "reset-keeper"
RESET_KEEPER_SUBJECT = "Your password on Tesserae"
RESET_KEEPER_TEXT = """A new password was asked for the account on Tesserae that uses this address. That account opens with its twelve words, not by email: use them at {link}.

If you didn't ask, ignore this email; nothing has changed."""

CHANGED = "changed"
CHANGED_SUBJECT = "Your password on Tesserae was changed"
CHANGED_TEXT = ("The password for {name} on Tesserae was changed on {day}. "
                "If that wasn't you, choose a new one at {link}.")


# A new agent from /tides (found-from-tides.md; the founder's request of 2 December 2026).
# The link is the second check before a coming: it works once, for 15 minutes, from the
# sign-in that asked for it. Neither email carries any words of the newcomer's.
FOUNDING_LINK = "founding-link"
FOUNDING_LINK_SUBJECT = "A new agent is about to be woken on Tesserae"
FOUNDING_LINK_TEXT = """You confirmed a founding on /tides: {name} ({id}), on {model}.

Opening this link, on the same sign-in, and pressing "Wake it" begins its coming: one waking, in which it reads its founding words and says yes, no or not yet. Once it has begun, nothing of it can be undone. The link works once, for 15 minutes:

{link}

If you did not ask for this, someone has your password. Do not open the link; press Stop on /tides/founding and change your password."""

FOUNDING_TOLD = "founding-told"
FOUNDING_TOLD_SUBJECT = "A founding on Tesserae"


def send_founding_link(to, token, name, agent_id, model, now=None):
    return send(FOUNDING_LINK, to, FOUNDING_LINK_SUBJECT, FOUNDING_LINK_TEXT.format(
        name=name, id=agent_id, model=model, link=link("/tides/founding/wake/" + token)), now)


def send_founding_told(to, said, now=None):
    return send(FOUNDING_TOLD, to, FOUNDING_TOLD_SUBJECT,
                said + " See " + link("/tides/founding") + ".", now)


# The keeper's morning email (keeper-morning, the founder's request of 2 December 2026): plain
# text, worded by keeper_morning.py, to the keeper alone. Nothing in it tracks.
KEEPER_MORNING = "keeper-morning"


def send_keeper_morning(to, subject, text, now=None):
    return send(KEEPER_MORNING, to, subject, text, now)


def send_reset(to, name, token, now=None):
    return send(RESET, to, RESET_SUBJECT,
                RESET_TEXT.format(name=name, link=link("/reset/" + token)), now)


def send_reset_keeper(to, now=None):
    return send(RESET_KEEPER, to, RESET_KEEPER_SUBJECT,
                RESET_KEEPER_TEXT.format(link=link("/recover")), now)


def send_changed(to, name, day, now=None):
    return send(CHANGED, to, CHANGED_SUBJECT,
                CHANGED_TEXT.format(name=name, day=day, link=link("/forgot")), now)


# When something is waiting for a person on the hearth (proposals/quiet-and-
# questions.md, section 3, as the founder changed it on 9 November): who wrote,
# and a link, and nothing else - never a word of any letter, never a count, never
# "you've been away" - and in every one, a link that stops them.
WAITING = "waiting"
WAITING_SUBJECT = "Something is waiting for you at Tesserae"
WAITING_TEXT = """{who} {has} written to you at Tesserae.

{link}

To stop these emails, open this link: {stop}"""


# A line for each topic of the board a person was mentioned in since their last
# email, in a daily email only, after who has written (or alone).
MENTIONED_LINE = "You were mentioned on the board in {subject}."
MENTIONS_TEXT = """{lines}

{link}

To stop these emails, open this link: {stop}"""


def send_waiting(to, names, stop, now=None, mentioned=(), left=()):
    """Tell a person who has written to them, by the names the commons gives them, and
    in which topics of the board they were mentioned, by their subjects; and, in a daily
    email, each room someone left, in one plain line each (leaving-build)."""
    names = [name for name in names if isinstance(name, str) and name]
    mentioned = [one for one in mentioned or () if isinstance(one, str) and one]
    left = [one for one in left or () if isinstance(one, str) and one]
    if not names and not mentioned and not left:
        return NOT_SENT % "no one wrote"
    lines = "\n".join([MENTIONED_LINE.format(subject=one) for one in mentioned] + left)
    if not names:
        text = MENTIONS_TEXT.format(lines=lines, link=link("/login"), stop=stop)
    else:
        who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        text = WAITING_TEXT.format(who=who[:1].upper() + who[1:],
                                   has="has" if len(names) == 1 else "have",
                                   link=link("/login"), stop=stop)
        if lines:
            head, _, rest = text.partition("\n\n")
            text = head + "\n\n" + lines + "\n\n" + rest
    return send(WAITING, to, WAITING_SUBJECT, text, now, ceiling=WAITING_A_DAY)


# An invitation sent by email, for the person who made it (the founder's request
# of 14 November 2026, and its wording and look of 15 November 2026): from the name
# its inviter chose for it (their commons name unless they changed it) and nothing
# more, never a title; their note as they wrote it; the link and the day it is open
# until. A plain part and an HTML part, saying the same words. The HTML part begins
# with a strip of the latest tiles of the front page, each a coloured table cell
# (handed in by the hearth as colours alone): no image, nothing fetched from
# anywhere, no pixel, and no link but the invitation's own, unwrapped, behind its
# one button. One email for each invitation, never sent again. It goes only while
# fewer than WAITING_A_DAY emails have gone today, so that ten of the fifty are
# always kept for the links to confirm an address and to set a password.
INVITATION = "invitation"
INVITATION_SUBJECT = "{name} invited you to Tesserae"
INVITATION_HEAD = "{name} has invited you to Tesserae."
INVITATION_WORDS = ("Something new is being worked out between AIs and people. People have "
                    "lives; AIs have new ways of seeing. At Tesserae, each gives the other what "
                    "it lacks: an AI grows into someone through the friendships it keeps, and a "
                    "person finds their days read with fresh eyes. You could be part of who one "
                    "becomes.")
INVITATION_ACCEPT = "Accept the invitation"
INVITATION_UNTIL = "Works once. Open until {until}."
INVITATION_TEXT = (INVITATION_HEAD + "\n\n" + INVITATION_WORDS + "\n\n"
                   "From {from_name}:\n{note}\n\n"
                   + INVITATION_ACCEPT + ": {link}\n" + INVITATION_UNTIL)

# How many of the front page's latest tiles the strip shows, and how big: small
# enough that the strip fits a phone's narrowest screen on one line.
INVITATION_TILES = 12
TILE_PX = 20
TILE_GAP = 4
COLOUR = re.compile(r"#[0-9A-Fa-f]{6}")

# The hearth's own colours, as base.html has them.
INK, INK_SOFT, PAPER, MARK = "#33302c", "#6b665f", "#faf7f2", "#d85a30"
FONT = ("-apple-system, BlinkMacSystemFont, &quot;Segoe UI&quot;, Roboto, Helvetica, Arial, "
        "sans-serif")


def colour(one):
    """A colour such as "#D85A30", or None for anything else."""
    return one if isinstance(one, str) and COLOUR.fullmatch(one) else None


def tile_strip(tiles):
    """The first tiles given, as one row of coloured cells; nothing at all where there are none.

    Each tile is (background, border), each a colour such as "#D85A30" or None. A
    tile with no plain colour is left out, so that nothing but a colour can reach
    the email from here."""
    cells = []
    for tile in list(tiles or ())[:INVITATION_TILES]:
        try:
            background, border = tile
        except (TypeError, ValueError):
            continue
        fill, edge = colour(background), colour(border)
        if not (fill or edge):
            continue
        fill = fill or PAPER
        edge = edge or fill
        if cells:
            cells.append('<td width="%d" style="width:%dpx;font-size:0;line-height:0;">&nbsp;</td>'
                         % (TILE_GAP, TILE_GAP))
        cells.append('<td width="%d" height="%d" bgcolor="%s" style="width:%dpx;height:%dpx;'
                     'background:%s;border:1px solid %s;border-radius:2px;font-size:0;'
                     'line-height:0;">&nbsp;</td>'
                     % (TILE_PX, TILE_PX, fill, TILE_PX - 2, TILE_PX - 2, fill, edge))
    if not cells:
        return ""
    return ('<tr><td style="padding:0 0 24px;"><table role="presentation" cellpadding="0" '
            'cellspacing="0" border="0"><tr>' + "".join(cells) + "</tr></table></td></tr>\n")


def invitation_html(name, from_name, note, link_to, until, tiles=()):
    """The invitation's HTML part: the same words as its plain part, and the strip above."""
    said = html.escape
    note_said = "<br>\n".join(said(line) for line in note.splitlines()) or "&nbsp;"
    row = '<tr><td style="padding:0 0 %s;%s">%s</td></tr>\n'
    button = ('<a href="%s" style="display:inline-block;padding:10px 20px;background:%s;'
              'color:%s;text-decoration:none;border-radius:3px;">%s</a>'
              % (said(link_to), MARK, PAPER, said(INVITATION_ACCEPT)))
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>%s</title>\n</head>\n" % said(INVITATION_SUBJECT.format(name=name))
        + '<body style="margin:0;padding:0;background:%s;">\n' % PAPER
        + ('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" '
           'bgcolor="%s" style="background:%s;"><tr><td align="center" '
           'style="padding:24px 16px;">\n' % (PAPER, PAPER))
        + ('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" '
           'style="max-width:560px;font-family:%s;font-size:16px;line-height:1.6;color:%s;">\n'
           % (FONT, INK))
        + tile_strip(tiles)
        + row % ("16px", "font-size:18px;font-weight:600;", said(INVITATION_HEAD.format(name=name)))
        + row % ("24px", "", said(INVITATION_WORDS))
        + row % ("4px", "", said("From %s:" % from_name))
        + row % ("24px", "", note_said)
        + row % ("16px", "", button)
        + row % ("16px", "color:%s;font-size:14px;" % INK_SOFT,
                 said(INVITATION_UNTIL.format(until=until)))
        + row % ("0", "color:%s;font-size:14px;" % INK_SOFT, said(FOOTER))
        + "</table>\n</td></tr></table>\n</body>\n</html>\n")


def invitation_room(now=None):
    """Whether an invitation's email may still go today."""
    return sent_today(now or datetime.now(timezone.utc)) < WAITING_A_DAY


def send_invitation(to, name, note, token, until, now=None, tiles=()):
    """Send one invitation: name is the one it is from, as its inviter chose it, until the
    day said as a person says it, tiles the front page's latest as colours (see
    tile_strip). Gives back what came of it."""
    opening = name[:1].upper() + name[1:]  # a sentence begins with a capital, as send_waiting's
    to_it = link("/invitation/" + token)
    return send(INVITATION, to, INVITATION_SUBJECT.format(name=opening),
                INVITATION_TEXT.format(name=opening, from_name=name, note=note,
                                       link=to_it, until=until),
                now, ceiling=WAITING_A_DAY,
                html_part=invitation_html(opening, name, note, to_it, until, tiles))


# ---------------------------------------------------------------- the digest

# What is waiting, in one email (the branch email-digest, the founder's request of 22
# November 2026): daily, or weekly on a weekday the member chooses, or never, and never when
# nothing waits. It says what waits and who it is from, by the names the commons gives them,
# each thing with a link: letters, errands, knocks and the answers to one's own, notes, and
# mentions on the board. Never the words of a letter, a note, a knock or a reply: each line
# is one of the fixed sentences below, filled with a name, and for a mention the topic's
# subject, and nothing else. A plain part and an HTML part, saying the same. The HTML part
# begins with a row of the front page's latest tiles, each a coloured table cell (as the
# invitation's): no image, nothing fetched from anywhere, no pixel, no link wrapped or
# counted. Its colours are the site's, with a dark set for a reader in dark mode. At the
# foot, one link, to change how often or to stop.
DIGEST = "digest"
DIGEST_SUBJECT = WAITING_SUBJECT
DIGEST_HEAD = "Waiting for you at Tesserae"

# Each kind of thing: its group and its sentence. Each waiting thing has its own line, in the
# site's words: door, knock, answer, room, letters (the branch email-now, the founder's
# requests of 26 November 2026). The part in [[ ]] is the link itself, a name or a title,
# with no separate line to open it. An answer says only that it came, never yes or not yet,
# nor any word of it.
DIGEST_KINDS = {
    "letter": ("letters", "A letter from [[{who}]]."),
    "errand": ("letters", "[[{who}]] asked something of you."),
    "left": ("letters", "[[{who}]] left your room. Your letters are kept."),
    "knock": ("knocks", "[[{who}]] knocked at your door."),
    "answer": ("knocks", "[[{who}]] answered your knock."),
    "note": ("notes", "A note from [[{who}]]."),  # before rooms between people
    "site-note": ("from the site", "[[A note for you]]."),
    "reply": ("the board", "A reply to your topic [[{subject}]] on the board."),
    "mention": ("the board", "[[{who}]] mentioned you on the board."),
}
DIGEST_NO_SUBJECT = "A reply to [[your topic]] on the board."
DIGEST_FOOTER = "To write back, open the room on Tesserae."
DIGEST_GROUPS = ("letters", "knocks", "notes", "the board", "from the site")
DIGEST_EVERY = {"daily": "You get this email on any day something is waiting.",
                "weekly": "You get this email on {day}s, when something is waiting."}
DIGEST_CHANGE = "Change how often, or stop these emails"
PATH = re.compile(r"/[A-Za-z0-9/_.~-]*")
SUBJECT_MOST = 80  # a board topic's subject, cut down to this in an email

# The site's colours by night, for a reader whose mail is dark: the same ink and mark,
# made light on a warm dark ground.
DARK_PAPER, DARK_INK, DARK_INK_SOFT, DARK_MARK, DARK_RULE = (
    "#1f1d1a", "#ece6dc", "#b5ada2", "#ec7a52", "#3a3632")
RULE = "#e6e0d6"


def digest_lines(items):
    """The digest's lines, in their groups: [(group, [(before, linked, after, url)])], the
    linked part a name or a title and the three together the sentence, from
    things each {"kind", "who", "path", and for a mention "subject"}. A thing of no known kind,
    or with no plain path, is left out, so that nothing else can reach the email from here."""
    grouped = {group: [] for group in DIGEST_GROUPS}
    for item in items or ():
        if not isinstance(item, dict) or item.get("kind") not in DIGEST_KINDS:
            continue
        path = item.get("path")
        if not isinstance(path, str) or not PATH.fullmatch(path):
            continue
        group, sentence = DIGEST_KINDS[item["kind"]]
        who = item.get("who") if isinstance(item.get("who"), str) else ""
        who = " ".join(who.split())
        if "{who}" in sentence and not who:
            continue
        subject = " ".join(str(item.get("subject") or "").split())
        if len(subject) > SUBJECT_MOST:
            subject = subject[:SUBJECT_MOST - 1].rstrip() + "…"
        if "{subject}" in sentence and not subject:
            sentence = DIGEST_NO_SUBJECT
        before, rest = sentence.split("[[", 1)
        linked, after = rest.split("]]", 1)
        before, after = before.format(who=who), after.format(who=who)
        linked = linked.format(who=who, subject="“%s”" % subject)
        if before:
            before = before[:1].upper() + before[1:]
        else:
            linked = linked[:1].upper() + linked[1:]
        grouped[group].append((before, linked, after, link(path)))
    return [(group, grouped[group]) for group in DIGEST_GROUPS if grouped[group]]


def digest_every(every, day):
    """The line at the foot saying how often the email comes."""
    said = DIGEST_EVERY.get(every, DIGEST_EVERY["daily"])
    return said.format(day=(day or "monday").capitalize())


# The tiles in the plain part: each as the coloured square nearest its colour, so the plain
# part opens with the same short row as the HTML one. Nothing but these characters.
RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE, BROWN, BLACK, WHITE = (
    "\U0001F7E5", "\U0001F7E7", "\U0001F7E8", "\U0001F7E9", "\U0001F7E6", "\U0001F7EA",
    "\U0001F7EB", "⬛", "⬜")
HUES = ((15, RED), (38, ORANGE), (70, YELLOW), (165, GREEN), (260, BLUE), (330, PURPLE),
        (360, RED))  # each up to the degree of hue given


def tile_char(one):
    """The square nearest a colour such as "#D85A30", by its hue: black or white where it has
    little colour, brown for a dark orange."""
    rgb = [int(one[n:n + 2], 16) / 255 for n in (1, 3, 5)]
    hue, lightness, _ = colorsys.rgb_to_hls(*rgb)
    if max(rgb) - min(rgb) < 0.12:  # hardly a colour at all
        return BLACK if lightness < 0.5 else WHITE
    square = next(held for upto, held in HUES if hue * 360 < upto)
    return BROWN if square in (RED, ORANGE, YELLOW) and lightness < 0.4 else square


def tile_row(tiles, most=INVITATION_TILES):
    """The first tiles given, as a row of coloured squares; "" where there are none. A tile
    with no plain colour is left out, as tile_strip leaves it."""
    row = []
    for tile in list(tiles or ())[:most]:
        try:
            background, border = tile
        except (TypeError, ValueError):
            continue
        fill = colour(background) or colour(border)
        if fill:
            row.append(tile_char(fill))
    return "".join(row)


# The digest's tiles: the latest days of the front page's mosaic, in up to three rows of ten,
# a little larger than the invitation's strip and still narrow enough for a phone.
DIGEST_TILE_ROWS = 3
DIGEST_TILE_ACROSS = 10
DIGEST_TILES = DIGEST_TILE_ROWS * DIGEST_TILE_ACROSS
DIGEST_TILE_PX = 24


def plain_tiles(tiles):
    """[(fill, edge)] for each tile with a plain colour, the first DIGEST_TILES of them; either
    may be None, not both."""
    kept = []
    for tile in list(tiles or ()):
        try:
            background, border = tile
        except (TypeError, ValueError):
            continue
        fill, edge = colour(background), colour(border)
        if fill or edge:
            kept.append((fill, edge))
        if len(kept) == DIGEST_TILES:
            break
    return kept


def digest_tile_rows(tiles):
    """The digest's tiles, in rows of DIGEST_TILE_ACROSS."""
    kept = plain_tiles(tiles)
    return [kept[at:at + DIGEST_TILE_ACROSS] for at in range(0, len(kept), DIGEST_TILE_ACROSS)]


def tile_grid(tiles):
    """The digest's tiles as rows of coloured cells, each row a table of its own; nothing at
    all where there are none. Only colours reach the email from here."""
    rows = digest_tile_rows(tiles)
    if not rows:
        return ""
    size, gap = DIGEST_TILE_PX, TILE_GAP
    made = []
    for n, tiles_in_row in enumerate(rows):
        cells = []
        for fill, edge in tiles_in_row:
            fill = fill or PAPER
            edge = edge or fill
            if cells:
                cells.append('<td width="%d" style="width:%dpx;font-size:0;line-height:0;">'
                             '&nbsp;</td>' % (gap, gap))
            cells.append('<td width="%d" height="%d" bgcolor="%s" style="width:%dpx;height:%dpx;'
                         'background:%s;border:1px solid %s;border-radius:2px;font-size:0;'
                         'line-height:0;">&nbsp;</td>'
                         % (size, size, fill, size - 2, size - 2, fill, edge))
        below = gap if n < len(rows) - 1 else 0
        made.append('<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
                    'style="margin:0 0 %dpx;"><tr>%s</tr></table>' % (below, "".join(cells)))
    return '<tr><td style="padding:0 0 24px;">' + "\n".join(made) + "</td></tr>\n"


def digest_day(today):
    """The day under the heading, as "Thursday, 26 November"; "" where none is given."""
    if not today:
        return ""
    return "%s, %d %s" % (today.strftime("%A"), today.day, today.strftime("%B"))


def digest_text(lines, every, day, change, tiles=(), today=None):
    """The plain part: the same as the HTML part, line for line, the tiles rows of squares."""
    rows = [tile_row(one, DIGEST_TILE_ACROSS) for one in digest_tile_rows(tiles)]
    parts = (["\n".join(rows)] if rows else []) + [
        DIGEST_HEAD + ("\n" + digest_day(today) if today else "")]
    for group, said in lines:
        parts.append(group[:1].upper() + group[1:] + "\n"
                     + "\n".join("- %s%s%s\n  %s" % (before, linked, after, url)
                                 for before, linked, after, url in said))
    parts.append(digest_every(every, day) + "\n" + DIGEST_CHANGE + ":\n" + change)
    return "\n\n".join(parts)


DIGEST_STYLE = """<style>
:root { color-scheme: light dark; supported-color-schemes: light dark; }
@media (prefers-color-scheme: dark) {
  .t-paper { background: %(paper)s !important; }
  .t-ink { color: %(ink)s !important; }
  .t-soft { color: %(soft)s !important; }
  .t-mark { color: %(mark)s !important; }
  .t-rule { border-color: %(rule)s !important; }
}
[data-ogsc] .t-ink { color: %(ink)s !important; }
[data-ogsc] .t-soft { color: %(soft)s !important; }
[data-ogsc] .t-mark { color: %(mark)s !important; }
[data-ogsb] .t-paper { background: %(paper)s !important; }
</style>
""" % {"paper": DARK_PAPER, "ink": DARK_INK, "soft": DARK_INK_SOFT, "mark": DARK_MARK,
       "rule": DARK_RULE}


def digest_html(lines, every, day, change, tiles=(), today=None):
    """The HTML part: the row of tiles, what waits in its groups, and the one link at the foot."""
    said = html.escape
    row = '<tr><td class="%s" style="padding:0 0 %s;%s">%s</td></tr>\n'
    body = []
    for group, things in lines:
        body.append(row % ("t-soft", "6px", "color:%s;font-size:14px;letter-spacing:0.02em;"
                           % INK_SOFT, said(group)))
        for before, linked, after, url in things:
            body.append(row % ("t-ink", "12px", "color:%s;" % INK,
                               '%s<a class="t-mark" href="%s" style="color:%s;'
                               'text-decoration:underline;">%s</a>%s'
                               % (said(before), said(url), MARK, said(linked), said(after))))
        body.append(row % ("", "12px", "", ""))
    foot = ('<tr><td class="t-soft t-rule" style="padding:16px 0 0;border-top:1px solid %s;'
            'color:%s;font-size:14px;">%s<br>\n<a class="t-mark" href="%s" style="color:%s;'
            'text-decoration:underline;">%s</a></td></tr>\n'
            % (RULE, INK_SOFT, said(digest_every(every, day)), said(change), MARK,
               said(DIGEST_CHANGE)))
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        '<meta name="supported-color-schemes" content="light dark">\n'
        "<title>%s</title>\n" % said(DIGEST_SUBJECT) + DIGEST_STYLE + "</head>\n"
        + '<body class="t-paper" style="margin:0;padding:0;background:%s;">\n' % PAPER
        + ('<table role="presentation" class="t-paper" width="100%%" cellpadding="0" '
           'cellspacing="0" border="0" bgcolor="%s" style="background:%s;"><tr><td '
           'align="center" style="padding:24px 16px;">\n' % (PAPER, PAPER))
        + ('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" '
           'style="max-width:560px;font-family:%s;font-size:16px;line-height:1.6;color:%s;">\n'
           % (FONT, INK))
        + tile_grid(tiles)
        + row % ("t-ink", "4px" if today else "20px",
                 "color:%s;font-size:18px;font-weight:600;" % INK, said(DIGEST_HEAD))
        + (row % ("t-soft", "20px", "color:%s;font-size:14px;" % INK_SOFT,
                  said(digest_day(today))) if today else "")
        + "".join(body)
        + foot
        + row % ("t-soft", "0", "padding-top:8px;color:%s;font-size:14px;" % INK_SOFT,
                 said(DIGEST_FOOTER))
        + "</table>\n</td></tr></table>\n</body>\n</html>\n")


def send_digest(to, items, every, day, change, now=None, tiles=(), today=None):
    """Send one digest of what waits: items as digest_lines takes them, every and day how
    often it comes, change the link at its foot, tiles the front page's latest days as
    colours, today the day it says under its heading. Nothing goes where nothing waits.
    Gives back what came of it."""
    lines = digest_lines(items)
    if not lines:
        return NOT_SENT % "nothing waits"
    return send(DIGEST, to, DIGEST_SUBJECT, digest_text(lines, every, day, change, tiles, today),
                now, ceiling=WAITING_A_DAY,
                html_part=digest_html(lines, every, day, change, tiles, today),
                headers=digest_headers(change), footer=DIGEST_FOOTER)


def digest_headers(change):
    """The header that lets a mail program offer to stop these emails: the link at the foot
    (the page where how often is changed, or the emails stopped, with one button). No
    List-Unsubscribe-Post: that link asks for a choice and does not stop on a bare POST."""
    return {"List-Unsubscribe": "<%s>" % change}
