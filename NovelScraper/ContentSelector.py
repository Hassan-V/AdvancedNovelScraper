from __future__ import annotations
import asyncio

from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.common.by import By
from typing import List, Dict, Optional, Any
from selenium.webdriver.remote.webelement import WebElement
from selenium.common.exceptions import NoSuchElementException
from NovelScraper import StateUtilities


class ContentSelector:
    def __init__(self, selector_url: str, driver: WebDriver = None, proxies: Optional[Dict[str, Any]] = None) -> None:
        """
        A class to dynamically select the XPath or CSS Selector for specific content on a webpage.
        Intended to be used once per domain to fetch and store the selector. For scraping and fetching data,
        a lightweight class/method should be used. This can also be employed as a fallback measure if the stored selector fails.

        :param selector_url: The URL of the page whose content selector is to be fetched.
        :param driver: (Optional) A WebDriver instance. If not provided, a new driver is initialized using URLFetcher.
        """
        self.url = selector_url
        if driver is None:
            self.driver = StateUtilities.init_driver(proxies)
        else:
            self.driver = driver

    def get_wrapper_elements(self, paragraphs: List[WebElement], max_depth: int = 2) -> dict[
        str | None, dict[str, str | None | list[Any]]]:
        """
        Maps paragraphs to their parent wrappers based on the closest ancestor with an identifiable attribute.

        :param paragraphs: A list of WebElements representing the paragraph tags to be analyzed.
        :param max_depth: The maximum depth of ancestors to consider when searching for a valid wrapper.
        :return: A dictionary mapping wrapper identifiers (id, class, or tag) to the list of paragraph elements they contain.
        """
        wrapper_map = {}

        for p in paragraphs:
            try:
                parent = self.find_valid_ancestor(p, max_depth)

                if parent:
                    identifier = parent.get_attribute('id') or parent.get_attribute('class') or parent.tag_name

                    if identifier not in wrapper_map:
                        wrapper_map[identifier] = {'id': parent.get_attribute('id'),
                                                   'class': parent.get_attribute('class'),
                                                   'tag': parent.tag_name,
                                                   'elements': []}
                    wrapper_map[identifier]['elements'].append(p)
            except NoSuchElementException:
                continue

        return wrapper_map

    @staticmethod
    def find_valid_ancestor(element: WebElement, max_depth: int) -> Optional[WebElement]:
        """
        Finds the nearest ancestor element that has a valid identifying attribute (id or class).

        :param element: The WebElement to start searching from.
        :param max_depth: The maximum depth of ancestors to traverse.
        :return: The first valid ancestor element found, or None if no valid ancestor exists.
        """
        current_element = element
        current_depth = 0

        while current_depth < max_depth:
            try:
                parent = current_element.find_element(By.XPATH, 'ancestor::*[not(self::p)][1]')

                if parent.get_attribute('id') or parent.get_attribute('class'):
                    return parent

                current_element = parent
                current_depth += 1
            except NoSuchElementException:
                break

        return None

    @staticmethod
    def find_largest_wrapper(wrapper_map: Dict[str, Dict[str, List[WebElement]]]) -> dict[str, list[WebElement]] | dict[
        str, None]:
        """
        Identifies the wrapper containing the most paragraph elements, with a minimum threshold of 10 paragraphs.

        :param wrapper_map: A dictionary mapping wrapper identifiers to lists of paragraph elements.
        :return: A dictionary containing 'id', 'class', and 'tag' of the largest wrapper.
        """
        largest_wrapper = None
        max_count = 0

        for wrapper_identifier, wrapper_info in wrapper_map.items():
            elements = wrapper_info['elements']
            if len(elements) >= 10 and len(elements) > max_count:
                max_count = len(elements)
                largest_wrapper = wrapper_info

        if largest_wrapper:
            return {'id': largest_wrapper['id'], 'class': largest_wrapper['class'], 'tag': largest_wrapper['tag']}
        else:
            return {'id': None, 'class': None, 'tag': None}

    async def fetch_content_selector(self) -> Dict[str, Optional[str]]:
        """
        Fetches and identifies the content selector for the page based on paragraph wrappers.

        :return: A dictionary containing 'id', 'class', and 'tag' of the most suitable wrapper for extracting content.
        """
        self.driver.get(self.url)
        paragraphs = self.driver.find_elements(By.TAG_NAME, 'p')

        print("attempting content selector")
        wrapper_map = self.get_wrapper_elements(paragraphs)

        largest_wrapper_info = self.find_largest_wrapper(wrapper_map)
        self.driver.quit()
        return largest_wrapper_info


# Example usage
async def main():
    url: str = "https://lightnovel.novelupdates.net/book/i-am-the-source-of-darkness-causing-chaos-in-the-eternal-heavens/chapter-1-transmigration-into-xuanhuan-starting-with-canceling-the-engagement"
    selector = ContentSelector(url)
    largest_content = await selector.fetch_content_selector()
    print(largest_content)


if __name__ == '__main__':
    asyncio.run(main())
