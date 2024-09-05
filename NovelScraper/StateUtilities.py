#StateUtilities.py
from enum import Enum
from selenium import webdriver
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from fake_useragent import UserAgent

class Direction(Enum):
    FORWARD = 1
    BACKWARD = 0


class Status(Enum):
    SUCCESS = 0
    FAILURE = 1


class URLElement:
    def __init__(self, url: str, url_id: str, url_class: str) -> None:
        """
        A class to encapsulate urls with there class and id attributes.
        :param url: str     |   The URL of the page
        :param url_id:      |   The ID of the URL href
        :param url_class:   |   The class of the URL href
        """
        self.url = url
        self.url_id = url_id
        self.url_class = url_class

    def __str__(self) -> str:
        return f"\n{self.url}\nID: {self.url_id}\nClass:{self.url_class}"

    def __repr__(self) -> str:
        return self.__str__()

    def to_dict(self):
        return {"url":self.url, "url_id":self.url_id, "url_class":self.url_class}


def init_driver() -> webdriver.Firefox:
    """
    Set up and configure a headless Firefox WebDriver with a custom user agent.

    This method creates a headless Firefox WebDriver configured to use a randomly generated user agent,
    ideal for simulating different browsing contexts.

    :return: webdriver.Firefox instance, a configured Firefox WebDriver.
    """

    options = FirefoxOptions()
    options.add_argument('--headless')  # Run in headless mode
    options.add_argument('--no-sandbox')

    # Create a UserAgent instance and get a random user agent
    ua = UserAgent()
    user_agent = ua.firefox

    # Set the user agent
    profile = webdriver.FirefoxProfile()
    profile.set_preference('general.useragent.override', user_agent)

    # Create the Firefox driver with the custom profile
    driver = webdriver.Firefox(options=options)

    return driver