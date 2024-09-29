#StateUtilities.py
import random
import time
from enum import Enum
from selenium import webdriver
from selenium.common import WebDriverException
from selenium.webdriver.common.by import By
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


def get_current_ip(driver):
    """
    Get the current IP address being used by the WebDriver.

    :param driver: The WebDriver instance.
    :return: The IP address as a string.
    """
    driver.get("https://api.ipify.org")  # Use a service to get the IP address
    ip_element = driver.find_element(By.TAG_NAME, "pre")
    return ip_element.text

def init_driver(proxies_list: dict, use_proxy=False) -> webdriver.Firefox:
    max_retries = 5
    retries = 0

    while retries < max_retries:
        # If use_proxy is enabled, randomly choose a proxy from the JSON data list
        if use_proxy:
            proxy = random.choice(proxies_list["data"])
            proxy_ip_port = f"{proxy['ip']}:{proxy['port']}"
            protocol = proxy['protocols'][0]
            print(f"Trying proxy {proxy_ip_port} with protocol {protocol}")
        else:
            print("Initializing without proxy.")
            proxy_ip_port = None  # No proxy
            protocol = None

        options = FirefoxOptions()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.page_load_strategy = 'eager'

        ua = UserAgent()
        user_agent = ua.firefox

        profile = webdriver.FirefoxProfile()
        profile.set_preference('general.useragent.override', user_agent)
        profile.set_preference('permissions.default.image', 2)
        profile.set_preference('permissions.default.stylesheet', 2)
        profile.set_preference('dom.ipc.plugins.enabled.libflashplayer.so', 'false')
        profile.set_preference('browser.cache.disk.enable', True)  # Enable disk cache
        profile.set_preference('browser.cache.memory.enable', True)  # Enable memory cache
        profile.set_preference('media.peerconnection.enabled', False)  # Disable WebRTC
        profile.set_preference('network.dns.disablePrefetch', False)  # Enable DNS prefetching
        profile.set_preference('network.dns.disablePrefetchFromHTTPS', False)

        # Apply proxy settings only if use_proxy is True
        if use_proxy:
            profile.set_preference('network.proxy.type', 1)
            if protocol == "socks5":
                profile.set_preference('network.proxy.socks', proxy['ip'])
                profile.set_preference('network.proxy.socks_port', int(proxy['port']))
                profile.set_preference('network.proxy.socks_version', 5)
                profile.set_preference('network.proxy.socks_remote_dns', True)  # Use proxy for DNS
            else:
                profile.set_preference('network.proxy.http', proxy['ip'])
                profile.set_preference('network.proxy.http_port', int(proxy['port']))

        options.profile = profile

        try:
            driver = webdriver.Firefox(options=options)
            if use_proxy:
                print(f"Driver initialized successfully with proxy {proxy_ip_port}")
            else:
                print("Driver initialized successfully without proxy")

            current_ip = get_current_ip(driver)
            print(f"IP Detected: {current_ip}")
            if use_proxy and proxy_ip_port in current_ip:
                print(f"Proxy {proxy_ip_port} is working correctly.")
                return driver
            elif not use_proxy:
                return driver
            else:
                print(f"Proxy {proxy_ip_port} is leaking. IP address detected: {current_ip}")

        except WebDriverException as e:
            if use_proxy:
                print(f"Proxy {proxy_ip_port} failed: {str(e)}")
            else:
                print(f"Driver initialization failed: {str(e)}")
            retries += 1
            time.sleep(2)

    raise Exception("Max retries reached, unable to initialize a driver.")
