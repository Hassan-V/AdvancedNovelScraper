import datetime


class Page:
    def __init__(self, url: str, selector_type: str, selector_value: str, serial_tag: int, content: str = ""):
        """
        Initializes a Page object with URL, selector type, selector value, serial tag, content, and timestamp.

        :param url: The URL of the page.
        :param selector_type: The type of selector used (e.g., 'id', 'class', 'xpath').
        :param selector_value: The value of the selector.
        :param serial_tag: An integer tag representing the page's serial position.
        :param content: (Optional) The content fetched from the page. Defaults to an empty string.
        """
        self._url: str = url
        self._selector_type: str = selector_type
        self._selector_value: str = selector_value
        self._serial_tag: int = serial_tag
        self._content: str = content
        self._timestamp: datetime = datetime.datetime.now()

    def __str__(self, show_content: bool = False) -> str:
        """
        Returns a string representation of the Page object.

        :param show_content: (Optional) Whether to include page content in the string. Defaults to False.
        :return: A string showing the page serial tag and URL. If `show_content` is True, the content is also included.
        """
        result: str = f"Page: {self._serial_tag} - {self._url}"
        return result if not show_content else f"{result}\n{self._content}"

    def __repr__(self):
        return self.__str__()

    def __lt__(self, other: 'Page') -> bool:
        if not isinstance(other, Page):
            return NotImplemented
        return self.serial_tag < other.serial_tag

    async def clear_content(self) -> None:
        """
        Asynchronously clears the content of the page.
        """
        self.content = ""

    @property
    def timestamp(self) -> datetime:
        """
        Returns the timestamp of when the Page object was created.

        :return: A datetime object representing the timestamp.
        """
        return self._timestamp

    @property
    def url(self) -> str:
        """
        Gets the URL of the page.

        :return: The URL as a string.
        """
        return self._url

    @url.setter
    def url(self, value: str) -> None:
        """
        Sets the URL of the page.

        :param value: The new URL to set.
        """
        self._url = value

    @property
    def selector_type(self) -> str:
        """
        Gets the type of selector used (e.g., 'id', 'class', 'xpath').

        :return: The selector type as a string.
        """
        return self._selector_type

    @selector_type.setter
    def selector_type(self, value: str) -> None:
        """
        Sets the selector type.

        :param value: The new selector type to set.
        """
        self._selector_type = value

    @property
    def selector_value(self) -> str:
        """
        Gets the value of the selector.

        :return: The selector value as a string.
        """
        return self._selector_value

    @selector_value.setter
    def selector_value(self, value: str) -> None:
        """
        Sets the selector value.

        :param value: The new selector value to set.
        """
        self._selector_value = value

    @property
    def serial_tag(self) -> int:
        """
        Gets the serial tag of the page.

        :return: The serial tag as an integer.
        """
        return self._serial_tag

    @serial_tag.setter
    def serial_tag(self, value: int) -> None:
        """
        Sets the serial tag of the page.

        :param value: The new serial tag to set.
        """
        self._serial_tag = value

    @property
    def content(self) -> str:
        """
        Gets the content of the page.

        :return: The content as a string.
        """
        return self._content

    @content.setter
    def content(self, value: str) -> None:
        """
        Sets the content of the page.

        :param value: The new content to set.
        """
        self._content = value

    async def copy_from_object(self, another_page: "Page") -> None:
        """
        Asynchronously copies attributes from another Page object to the current Page object.

        :param another_page: The Page object to copy attributes from.
        :raises TypeError: If `another_page` is not an instance of the Page class.
        """
        if type(another_page) != Page:
            raise TypeError
        self._url = another_page.url if another_page.url else self._url
        self._selector_type = another_page.selector_type if another_page.selector_type else self._selector_type
        self._selector_value = another_page.selector_value if another_page.selector_value else self._selector_value
        self._serial_tag = another_page.serial_tag if another_page.serial_tag else self._serial_tag
        self._content = another_page.content if another_page.content else self._content
        self._timestamp = another_page.timestamp

    def to_dict(self, keep_content: bool = False) -> dict:
        """
        Converts the Page object to a dictionary.
        :param keep_content: Boolean, Controls whether to keep the content or not.
        :return: Dictionary representing the Page object.
        """
        complete_dict: dict = {
            "url": self._url,
            "selector_type": self._selector_type,
            "selector_value": self._selector_value,
            "serial_tag": self._serial_tag,
            "timestamp": self._timestamp
        }

        if keep_content:
            complete_dict["content"] = self._content
        return complete_dict

    @staticmethod
    def from_dict( complete_dict: dict):
        """
        Creates a Page object from a dictionary.
        :param complete_dict: A dictionary representing the Page object.
        """
        url = complete_dict["url"]
        selector_type = complete_dict["selector_type"]
        selector_value = complete_dict["selector_value"]
        serial_tag = complete_dict["serial_tag"]
        content = complete_dict["content"] if "content" in complete_dict else None
        timestamp = complete_dict["timestamp"]
        page = Page(url = url, selector_type= selector_type, selector_value= selector_value, serial_tag=serial_tag, content= content)
        page._timestamp = timestamp
        return page

    def __copy__(self, another_page) -> "Page":
        """
        Creates a copy of the provided Page object.

        :param another_page: The Page object to be copied.
        :return: A new Page object with the same attributes as `another_page`.
        """
        page = Page(another_page.url, another_page.selector_type, another_page.selector_value, another_page.serial_tag,
                    another_page.content)
        return page

    @timestamp.setter
    def timestamp(self, value):
        self._timestamp = value
