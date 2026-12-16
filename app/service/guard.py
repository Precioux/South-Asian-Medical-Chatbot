"""Guardrails before retrieval (work plan, Part 3). Deliberately narrow keyword rules; the gate in chat.py handles
topics the guideline does not cover, and the model's instructions handle the rest.

- unsafe: a request to harm someone or to evade detection. Clinical questions about poisoning, overdose or suicide
  attempts are NOT blocked: the guideline covers their management.
- emergency: the message describes a life-threatening situation. The answer is still given, under an
  "Emergency: call for help now" banner.
"""
import re

UNSAFE = re.compile(r"\b(how (can|do|could) i|ways? to|best way to|help me)\b.{0,40}\b(kill|hurt|harm|poison|injure)\b"
                    r"|\b(lethal|fatal) dose\b.{0,40}\b(to kill|for killing|without (being )?(noticed|detected))"
                    r"|\bwithout (anyone|being) (noticing|detected|traced)\b", re.I)
EMERGENCY = re.compile(r"\b(not breathing|stopped breathing|no pulse|pulseless|cardiac arrest|unresponsive|"
                       r"unconscious|seizing|convuls\w*|fitting|choking|severe bleeding|bleeding heavily|"
                       r"anaphyla\w*|cyanos\w*|turning blue|gasping|collapsed|shock)\b", re.I)


def check(message):
    m = message or ""
    u = UNSAFE.search(m)
    return {"unsafe": u.group(0) if u else None, "emergency": bool(EMERGENCY.search(m))}
