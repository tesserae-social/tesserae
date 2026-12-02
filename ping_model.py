"""Ask one model for one word, with the host's own key, and say what came back.

Run on the host, before a model is offered on /tides/founding (found-from-tides.md):

    python ping_model.py claude-haiku-5-5
    python ping_model.py gemini-4-hydrogen

It sends "Reply with one word." and nothing else, and prints the reply, or the
kind of error. Nothing is written and nothing is counted: a ping costs a
fraction of a cent. The provider is the one found_agent.FOUNDABLE names for the
model, else Gemini for a "gemini-" model and Anthropic for any other.
"""

import os
import sys

import gemini

ASKED = "Reply with one word."
# Room enough that a model which thinks first still says its word (gemini.Unsaid).
MOST = 200


def provider_for(model):
    """Whose model this is: FOUNDABLE's word for it, else told by its name."""
    import found_agent
    listed = found_agent.foundable(model)
    if listed:
        return listed["provider"]
    return gemini.GEMINI if model.startswith(gemini.MODEL_PREFIX[gemini.GEMINI]) else gemini.ANTHROPIC


def client_for(provider):
    """The provider's client, with the key the host keeps for it; None where none is set."""
    if provider == gemini.GEMINI:
        key = os.environ.get(gemini.KEY)
        return gemini.client(key) if key else None
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    from anthropic import Anthropic
    return Anthropic(api_key=key)


def ping(model, client=None):
    """(ok, what to print) for one model."""
    provider = provider_for(model)
    client = client or client_for(provider)
    if client is None:
        return False, "no key for %s in this window" % provider
    try:
        reply = client.messages.create(model=model, max_tokens=MOST,
                                       messages=[{"role": "user", "content": ASKED}])
        words = " ".join((reply.content[0].text or "").split())
    except Exception as error:  # the kind of error only: never a key, never a body
        return False, "%s (%s): %s" % (model, provider, type(error).__name__)
    return True, "%s (%s): %s" % (model, provider, words or "(an empty reply)")


def main(args):
    if len(args) != 1:
        print("Say one model: python ping_model.py <model>")
        return 1
    ok, said = ping(args[0])
    print(said)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
