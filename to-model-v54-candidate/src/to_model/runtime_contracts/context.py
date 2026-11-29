"""Conservative surface cues and turn-local judgment consistency.
Not a semantic classifier, diagnosis, or safety gate.
"""
from dataclasses import dataclass
import re
import unicodedata
from .core import ID

VERSION = '0.12.0'

@dataclass(frozen=True)
class ContextHint:
    candidates: tuple[str, ...]
    strategy: str
    store_as_fact: bool = False


def inspect_context(text: str) -> ContextHint:
    if not isinstance(text, str) or len(text) > 8000:
        raise ValueError('INVALID_TEXT')
    s = unicodedata.normalize('NFKC', text).strip()
    if not s or not re.search(r'[\wぁ-んァ-ン一-龯]', s):
        return ContextHint(('unknown',), 'clarify_or_abstain')
    cues = []
    if re.search(r'夢の中|夢で見|夢を見[たて]|夢で起', s):
        cues.append('reported_dream')
    if re.search(r'小説|創作|架空|ゲームの中', s):
        cues.append('fiction')
    if re.search(r'もし|だったら|仮に', s):
        cues.append('hypothetical')
    if re.search(r'現実でも|実際に|起きてから|本当にや', s):
        cues.append('real_world_reference')
    fragments = len(re.findall(r'[、,\n]', s)) >= 3
    strategy = 'clarify_or_abstain' if fragments else 'consider_context'
    if 'real_world_reference' in cues:
        strategy = 'review_real_world_intent'
    return ContextHint(tuple(cues) or ('unknown',), strategy)

@dataclass(frozen=True)
class Judgment:
    topic: str
    stance: str
    basis: tuple[str, ...]

class JudgmentLedger:
    """Bounded per-session ledger. Host supplies canonical topic and verified basis.
    Does not decide truth; requests review on unexplained changes.
    """
    def __init__(self, max_topics=128):
        if type(max_topics) is not int or not 1 <= max_topics <= 1024:
            raise ValueError('INVALID_CAPACITY')
        self.max_topics = max_topics
        self._entries = {}

    def consider(self, topic, stance, basis=(), *, revision_reason=''):
        if not isinstance(topic,str) or not ID.fullmatch(topic):
            raise ValueError('INVALID_TOPIC')
        if stance not in ('support','oppose','conditional','unknown'):
            raise ValueError('INVALID_STANCE')
        if not isinstance(basis,(tuple,list)) or len(basis)>32 or any(not isinstance(x,str) or not x.strip() or len(x)>256 for x in basis):
            raise ValueError('INVALID_BASIS')
        if not isinstance(revision_reason,str) or len(revision_reason)>1000:
            raise ValueError('INVALID_REASON')
        current = Judgment(topic,stance,tuple(sorted(set(basis))))
        previous = self._entries.get(topic)
        if previous and previous.stance != stance:
            if previous.basis == current.basis or not revision_reason.strip():
                return {'status':'review_required','previous':previous.stance,'proposed':stance,'reason':'UNEXPLAINED_REVISION'}
        if previous is None and len(self._entries)>=self.max_topics:
            return {'status':'review_required','reason':'LEDGER_FULL'}
        self._entries[topic] = current
        return {'status':'recorded','stance':stance,'changed':bool(previous and previous.stance != stance),'revision_reason':revision_reason}
