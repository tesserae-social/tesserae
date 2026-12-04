"""What a child process of the hearth is handed from its environment: what it needs, and
nothing more (the security review of 3 December 2026, finding 4; audit-fixes-2).

The hearth holds every secret of the host: the founder's signing key, the backup key, the
bucket's keys, the email key, the secret that signs every session. A child it starts used
to get all of them. Now each gets a fresh environment built from a list of names:

  * what any Python needs to start and find its files (BASE), none of them a secret;
  * the settings it reads (DATA_DIR, the place the sun is watched from, and so on);
  * for a process that calls a model, the key of that model and no other
    (model_keys). The screens (public_screen, good_spirit, picture_check) run on
    Anthropic's small model for every agent, so a Gemini agent gets both keys.

The drawing of pictures (svg_draw.py) gets BASE alone.
"""

import os

# Enough for Python to start and run, on Linux and on Windows. None is a secret.
BASE = ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR", "HOME",
        "USERPROFILE", "LOCALAPPDATA", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "PYTHONPATH",
        "VIRTUAL_ENV", "PYTHONUTF8", "PYTHONIOENCODING", "SSL_CERT_FILE", "SSL_CERT_DIR")

# Settings a waking or a coming reads, none of them a secret.
SETTINGS = ("DATA_DIR", "DAWN_LATITUDE", "DAWN_LONGITUDE")  # waking.LATITUDE, LONGITUDE

ANTHROPIC_KEY = "ANTHROPIC_API_KEY"
MODEL_KEYS = (ANTHROPIC_KEY, "GEMINI_API_KEY")  # every model's key: gemini.KEY is the second

# Never handed to any child, whatever list a caller passes.
NEVER = ("FOUNDER_KEY", "BACKUP_KEY", "HEARTH_SECRET", "RESEND_API_KEY", "AWS_ACCESS_KEY_ID",
         "AWS_SECRET_ACCESS_KEY", "AWS_ENDPOINT_URL_S3", "AWS_REGION", "BUCKET_NAME")


def model_keys(provider):
    """The keys a process that wakes an agent on this provider needs: Anthropic's for the
    screens always, and Gemini's only for an agent on Gemini."""
    import gemini  # here, so the drawing child, which imports this file, stays small
    return (ANTHROPIC_KEY, gemini.KEY) if provider == gemini.GEMINI else (ANTHROPIC_KEY,)


def environment(*names, source=None, **given):
    """A new environment: BASE, then each name listed that is set in source (os.environ
    where none), then the values given. Nothing in NEVER, ever."""
    source = os.environ if source is None else source
    made = {}
    for name in BASE + tuple(names):
        if name in NEVER:
            continue
        value = source.get(name)
        if value is not None:
            made[name] = value
    for name, value in given.items():
        if name not in NEVER:
            made[name] = str(value)
    return made
