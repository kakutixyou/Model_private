"""Small host-supplied lexical index; interchangeable with existing KnowledgeRouter."""
from dataclasses import dataclass
import unicodedata
from itertools import islice

@dataclass(frozen=True)
class Entry:
    key: str
    text: str
    source: str
    domain: str = 'general'

class LocalIndex:
    def __init__(self, entries):
        self.entries = tuple(islice(entries,10001))
        if len(self.entries)>10000 or any(not isinstance(e,Entry) or any(not isinstance(v,str) for v in (e.key,e.text,e.source,e.domain)) or not e.key or not e.source or len(e.text)>16000 for e in self.entries):
            raise ValueError('INVALID_INDEX')
    def search(self, query, *, domains=('general',), limit=5):
        if not isinstance(query,str) or not 1<=len(query)<=256 or type(limit) is not int or not 1<=limit<=50:
            raise ValueError('INVALID_QUERY')
        norm=lambda s: unicodedata.normalize('NFKC',s).casefold()
        q=norm(query).strip()
        if not q: return []
        hits=[e for e in self.entries if e.domain in domains and q in norm(e.text)]
        return hits[:limit]
