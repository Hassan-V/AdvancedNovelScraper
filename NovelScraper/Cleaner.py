import re
import unicodedata
from typing import List, Optional, Union


class Cleaner:
    def __init__(self, domain: str, matchers: Optional[List[str]] = None, clean_data: bool = True) -> None:
        self.domain = domain
        self.clean_data = clean_data
        self._matchers = matchers if matchers else []

    def __str__(self):
        return f"Cleaner(domain={self.domain}, matchers={self.matchers}, clean_data={self.clean_data})"

    def __repr__(self):
        return self.__str__()

    @property
    def matchers(self) -> List[str]:
        return self._matchers

    @matchers.setter
    def matchers(self, value: List[str]) -> None:
        self._matchers = value

    def pop_matchers(self, matcher_value: str) -> None:
        if matcher_value in self._matchers:
            self._matchers.remove(matcher_value)

    def remove_matches(self, data: str) -> str:
        for matcher in self._matchers:
            data = re.sub(re.escape(matcher), '', data, flags=re.IGNORECASE)
        return data

    def clean_text(self, data: List[str]) -> Union[List[str], str]:
        global temp_data
        if not self.clean_data:
            return data

        temp_data = data
        if len(data) <= 2:
            temp_data = []
            for item in data:
                temp_data = temp_data + item.split('\n')

        cleaned_data = []
        for item in temp_data:
            item = unicodedata.normalize('NFKC', item)
            item = self.remove_matches(item)
            cleaned_data.append(item)

        self.add_p_tags(cleaned_data)
        return cleaned_data

    def to_dict(self) -> dict:
        return {
            'domain': self.domain,
            'matchers': self._matchers,
            'clean_data': self.clean_data
        }

    @staticmethod
    def from_dict(data: dict) -> 'Cleaner':
        domain = data.get('domain', '')
        clean_data = data.get('clean_data', False)

        # Check if the new structure is used
        if 'matchers' in data:
            matchers = data.get('matchers', [])
        else:
            filters = data.get('filters', [])
            patterns = data.get('patterns', [])
            matchers = filters + patterns

        return Cleaner(domain, matchers, clean_data)

    @staticmethod
    def add_p_tags(data: List[str]) -> None:
        for i in range(len(data)):
            data[i] = f"<p> {data[i]} </p>\n"


if __name__ == '__main__':
    new_cleaner = Cleaner("boxnovel.com", ["Mr.Scary", "Boxnovel.com"], clean_data=True)
    cleaned_string = new_cleaner.remove_matches("Hello to the world of new novels Mr.Scary ||| boXnoVel.com |||")
    print(cleaned_string)
