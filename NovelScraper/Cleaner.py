#Cleaner.py
import re
import unicodedata
from typing import List, Optional


class Cleaner:
    def __init__(self, domain: str, filters : Optional[List]=None, patterns: Optional[List] = None, clean_data: bool = False)-> None:
        self.domain = domain
        self.clean_data = clean_data
        self._filters = filters if filters else []
        self._patterns = patterns if patterns else []


    def __str__(self):
        pass

    def __repr__(self):
        return self.__str__()

    @property
    def filters(self) -> List:
        return self._filters

    @property
    def patterns(self) -> List:
        return self._patterns

    @patterns.setter
    def patterns(self, value) -> None:
        self.patterns = self.patterns + value

    def pop_filters(self,filter_value: str) -> None:
        self.filters = self.filters.remove(filter_value)

    def pop_patterns(self,patterns_value: str) -> None:
        self.patterns = self.patterns.remove(patterns_value)

    @filters.setter
    def filters(self, value: list)->None:
        self.filters = self.filters + value

    def remove_pattern(self, data: str,) -> str:
        #TODO
        pass
    def remove_exclusions(self, data: str) -> str:
        exclusions = self.filters
        escaped_exclusions = [re.escape(exclusion) for exclusion in exclusions]
        parsed_data = ''
        #TODO
        return str(parsed_data)

    def remove_last_p_tags(self, data: str, depth: int = 0) -> str:
        #TODO
        pass

    def clean_text(self, data: List[str]) -> List[str]:
        if not self.clean_data:
            return data
        data = unicodedata.normalize('NFKC', data)
        data = self.remove_pattern(data)
        data = self.remove_exclusions(data)
        data = self.remove_last_p_tags(data)
        return data

    def to_dict(self) -> dict:
        return {
            'domain': self.domain,
            'filters': self._filters,
            'patterns': self._patterns,
            'clean_data': self.clean_data
        }

    @staticmethod
    def from_dict(data):
        domain = data['domain']
        filters = data['filters']
        patterns = data['patterns']
        clean_data = data['clean_data']

        return Cleaner(domain, filters, patterns, clean_data)