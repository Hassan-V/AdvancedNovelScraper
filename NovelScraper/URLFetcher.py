#URLFetcher.py
import asyncio
import re
import inflect
from typing import List, Optional, Dict, Any

from NovelScraper import StateUtilities
from NovelScraper.Exceptions import *
from selenium import webdriver
from selenium.webdriver.common.by import By
from StateUtilities import URLElement


class URLFetcher:

    def __init__(self, url: str = None, current_page_number: int = None, driver: Optional[webdriver.Firefox] = None,
                 direction: Direction = Direction.FORWARD, depth: int = 1, proxies: Optional[Dict[str, Any]] = None) -> None:
        """
        Initialize the URLFetcher for dynamic URL fetching and attribute extraction.

        This class handles URL scraping, focusing on extracting relevant `id` or `class` attributes for storage
        and reuse. It also provides fallback mechanisms if previously stored attributes fail.

        :param url: str, the URL of the page to fetch.
        :param current_page_number: int, the current page number used to determine the scraping direction.
        :param driver: Optional[webdriver.Firefox], instance of the WebDriver to use for fetching URLs. Defaults to a new headless Firefox driver.
        :param direction: Direction, the direction to scrape (FORWARD or BACKWARD).
        :param depth: int, recursion depth for retrying URL fetches if a valid URL is not found.
        :raises InvalidDirectionError: If the given direction is not valid.
        """


        self.current_page_number: int = current_page_number
        self.url: str = url
        self.driver = driver if driver else StateUtilities.init_driver(proxies)

        self.direction = direction
        self.depth: int = depth
        self.link_details: List[Dict[str:str]] = []

        if direction.value not in [0,1]:
            raise InvalidDirectionError(direction.value)

    @property
    def url(self) -> str:
        """
        Get the URL of the page.

        :return: The URL as a string.
        """
        return self._url

    @url.setter
    def url(self, value: str) -> None:
        """
        Set the URL of the page.

        :param value: The new URL to set.
        """
        self._url = value

    @property
    def current_page_number(self) -> int:
        """
        Get the current page number.

        :return: The current page number as an integer.
        """
        return self._current_page_number

    @current_page_number.setter
    def current_page_number(self, value: int) -> None:
        """
        Set the current page number.

        :param value: The new page number to set.
        """
        self._current_page_number = value



    async def fetch_urls(self) -> List[URLElement]:
        """
        Fetch all URLs from the current page and collect their details.

        Navigates to the specified URL and extracts `href`, `id`, and `class` attributes from each anchor (`<a>`) element.
        The link details are stored as a list of `URLElement` objects. The WebDriver is terminated after fetching.

        :return: List[URLElement], a list of objects containing the URL, `id`, and `class` attributes of each link.
        """

        try:
            self.driver.get(self.url)
            links = self.driver.find_elements(By.XPATH, "//a")
            for link in links:
                href = link.get_attribute('href')
                if href:
                    self.link_details.append(URLElement(href, link.get_attribute('id'), link.get_attribute('class')))
        finally:
            self.driver.quit()
        return self.link_details

    def check_url(self, urls: List[URLElement], current_page: int) -> Optional[URLElement]:
        """
        Tests URLElement List according to the direction to fetch the next URL from the current Page, Responsible for
        Matching the Regular Expression / Regex.
        :param urls:            |   list of `URLElement` objects
        :param current_page:    |   int, the current page number
        :returns:               |   URLElement if successful, None otherwise
        """
        page_pattern = re.compile(
            r'(?:chap|chapter)[\D_]*(\d+|[IVXLCDM]+|[\w\-]+)(?:[\-](\d+))?',
            re.IGNORECASE
        )
        test_page = self.validate_direction(current_page)
        count = 0
        for url_data in urls:
            url = url_data.url
            page_match = page_pattern.search(url)
            if page_match:
                if (self.handle_int(page_match, test_page) or
                    self.handle_roman(page_match, test_page) or
                    not self.handle_words(test_page)) and (url_data.url_id or url_data.url_class):
                    return self.link_details[count]
            count +=1
        if self.depth <= 0:
            return None
        else:
            self.depth -= 1
            return self.check_url(urls, test_page)

    async def fetch_url(self) -> Optional[URLElement]:
        """
        An Endpoint method to aggregate the functionality of the whole class in a single method.
        :return: URLElement if Tests are successful, None otherwise.
        """
        if not self.url:
            raise ValueError("URL is not configured")

        elif self.current_page_number is None or self.current_page_number < 0:
            raise ValueError("Current page number is not configured")

        urls = await self.fetch_urls()
        result = self.check_url(urls, self.current_page_number)  # Awaiting check_url directly

        if result:
            return result
        else:
            return None

    def handle_roman(self, url_match: re.Match, test_page: int) -> bool:
        """
        Checks if the matched URL is the next intended URL in the series. Checks if the page number is in Roman Numerals
        :param url_match: re.Match object, None if no match is found
        :param test_page: int, page number of the next page in series
        :return: True if Test is successful, False otherwise.
        """
        match_part = url_match.group(0)
        page_number = self.roman_to_int(match_part[-(self.int_to_roman_length(test_page)):])
        return page_number == test_page

    @staticmethod
    def handle_int(url_match: re.Match, test_page) -> bool:
        """
        Check if the matched URL represents the next page in the series using integer numerals.

        :param url_match: re.Match, the regex match object for the URL pattern.
        :param test_page: int, the expected page number in the series.
        :return: bool, True if the URL corresponds to the expected page number, False otherwise.
        """

        page_part = url_match.group(1)
        if page_part.isdigit():
            return test_page == int(page_part)
        return False

    def handle_words(self, test_page: int) -> bool:
        """
        Checks if the matched URL is the next intended URL in the series. Checks if the page number is in English Words
        :return: True if Test is successful, False otherwise.
        """
        i_engine = inflect.engine()
        words = i_engine.number_to_words(test_page).replace('-', ' ')
        separated_words = words.split()

        new_words = []
        for word in separated_words:
            if word != 'and':
                new_words.append(word)

        pattern = r'\bchap|chapter\W*' + r'\S*'.join(re.escape(word) for word in new_words) + r'\b'
        return re.search(pattern, self.url, re.IGNORECASE) is not None


    def validate_direction(self, current_page: int) -> Optional[int]:
        """
        Validate the scraping direction based on the current page number.

        :param current_page: int, the current page number.
        :return: Optional[int], the next page number in the specified direction.
        :raises InvalidDirectionError: If the provided direction is invalid.
        """
        if self.direction.value == 1:
            return current_page + 1
        elif self.direction.value == 0:
            return current_page - 1
        else:
            raise InvalidDirectionError(self.direction.value)

    @staticmethod
    def roman_to_int(roman: str) -> int:
        """

        :param roman: str, A string that contains a roman numeral
        :return: Integer equivalent of the inserted roman numeral
        """
        roman_numeral_map = {
            'I': 1, 'V': 5, 'X': 10, 'L': 50,
            'C': 100, 'D': 500, 'M': 1000
        }
        roman = roman.upper()
        result = 0
        prev_value = 0
        for char in reversed(roman):
            value = roman_numeral_map.get(char, 0)
            if value < prev_value:
                result -= value
            else:
                result += value
            prev_value = value
        return result

    @staticmethod
    def int_to_roman_length(num: int) -> int:
        """
        A method to convert an integer to a roman numeral, and to determine its length.
        :returns: int, length of the roman equivalent of the inserted integer numeral.
        """
        val = [
            1000, 900, 500, 400,
            100, 90, 50, 40,
            10, 9, 5, 4,
            1
        ]
        syb = [
            "M", "CM", "D", "CD",
            "C", "XC", "L", "XL",
            "X", "IX", "V", "IV",
            "I"
        ]
        roman_num = ''
        for i in range(len(val)):
            count = int(num / val[i])
            roman_num += syb[i] * count
            num -= val[i] * count
        return len(roman_num)

    async def fetch_urls_to_list(self):
        urls: List[URLElement] = await self.fetch_urls()
        return [link.to_dict() for link in urls]

async def main():
    fetcher = URLFetcher()
    fetcher.url = "https://lightnovel.novelupdates.net/book/i-am-the-source-of-darkness-causing-chaos-in-the-eternal-heavens/chapter-1-transmigration-into-xuanhuan-starting-with-canceling-the-engagement"
    fetcher.current_page_number = 1
    fetcher.depth = 1
    result = await fetcher.fetch_urls_to_list()
    print(result)

if __name__ == "__main__":
    asyncio.run(main())