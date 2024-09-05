import re
import unicodedata
from typing import List, Optional


class Cleaner:
    def __init__(self, domain: str, filters: Optional[List[str]] = None, patterns: Optional[List[str]] = None,
                 clean_data: bool = False) -> None:
        self.domain = domain
        self.clean_data = clean_data
        self._filters = filters if filters else []
        self._patterns = patterns if patterns else []

    def __str__(self):
        return f"Cleaner(domain={self.domain}, filters={self.filters}, patterns={self.patterns}, clean_data={self.clean_data})"

    def __repr__(self):
        return self.__str__()

    @property
    def filters(self) -> List[str]:
        return self._filters

    @filters.setter
    def filters(self, value: List[str]) -> None:
        self._filters = value

    @property
    def patterns(self) -> List[str]:
        return self._patterns

    @patterns.setter
    def patterns(self, value: List[str]) -> None:
        self._patterns = value

    def pop_filters(self, filter_value: str) -> None:
        if filter_value in self._filters:
            self._filters.remove(filter_value)

    def pop_patterns(self, pattern_value: str) -> None:
        if pattern_value in self._patterns:
            self._patterns.remove(pattern_value)

    def remove_pattern(self, data: str) -> str:
        # Implement your pattern removal logic here
        for pattern in self._patterns:
            data = re.sub(pattern, '', data)
        return data

    def remove_exclusions(self, data: str) -> str:
        for exclusion in self._filters:
            data = re.sub(re.escape(exclusion), '', data)
        return data

    def remove_last_p_tags(self, data: str, depth: int = 0) -> str:
        # Implement logic to remove last <p> tags based on depth
        return data

    def clean_text(self, data: List[str]) -> List[str]:
        if not self.clean_data:
            return data

        cleaned_data = []
        for item in data:
            item = unicodedata.normalize('NFKC', item)
            #item = self.remove_pattern(item)
            #item = self.remove_exclusions(item)
            #item = self.remove_last_p_tags(item)
            cleaned_data.append(item)
        cleaned_data = self.test_add(cleaned_data)
        return cleaned_data

    def to_dict(self) -> dict:
        return {
            'domain': self.domain,
            'filters': self._filters,
            'patterns': self._patterns,
            'clean_data': self.clean_data
        }

    @staticmethod
    def from_dict(data: dict) -> 'Cleaner':
        domain = data['domain']
        filters = data['filters']
        patterns = data['patterns']
        clean_data = data['clean_data']

        return Cleaner(domain, filters, patterns, clean_data)

    def test_add(self,data: List[str]) -> List[str]:
        data[0] = 'Testing The parallel cleaner for epubs'
        return data