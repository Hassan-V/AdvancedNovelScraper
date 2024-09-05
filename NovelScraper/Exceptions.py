# Exceptions.py
from NovelScraper.StateUtilities import Direction, Status


class InvalidDirectionError(Exception):
    """
    Exception raised when an invalid direction is provided.

    Args:
        direction (Direction): The invalid direction that caused the exception.

    Example:
        raise InvalidDirectionError(direction)
    """

    def __init__(self, direction: Direction) -> None:
        super().__init__(f"Invalid direction: {direction}. Please choose 'next' or 'previous'.")


class UnconfiguredURLError(Exception):
    """
    Exception raised when a URL is not configured before making a call.

    Args:
        url (any): The invalid URL that caused the exception.

    Example:
        raise UnconfiguredURLError(url)
    """

    def __init__(self, url: any) -> None:
        super().__init__(f"Invalid URL: {url}. Please Configure URL before calling this function.")


class UnconfiguredCurrentPageNumberError(Exception):
    """
    Exception raised when the current page number is not configured.

    Args:
        page_number (any): The invalid page number that caused the exception.

    Example:
        raise UnconfiguredCurrentPageNumberError(page_number)
    """

    def __init__(self, page_number: any) -> None:
        super().__init__(
            f"Invalid Chapter Number: {page_number}. Please Configure Chapter Number before calling this function.")


class InvalidStatusCodeError(Exception):
    """
    Exception raised when an invalid status code is provided.

    Args:
        status_code (Status): The invalid status code that caused the exception.

    Example:
        raise InvalidStatusCodeError(status_code)
    """

    def __init__(self, status_code: Status) -> None:
        super().__init__(f'Invalid Status Code: {status_code}. Please choose "0" or "1".')

class InvalidStateError(Exception):
    """
    Exception raised when an invalid state is provided or configured incorrectly.

    Args:
        state (str): The invalid state that caused the exception.

    Example:
        raise InvalidStateError(state)
    """

    def __init__(self, state: str) -> None:
        """
        Initializes the InvalidStateError with a message indicating the invalid state.

        :param state: The invalid state that was encountered.
        """
        super().__init__(f"Invalid State: {state} may not be configured correctly")


class NoNewChapterFound(Exception):
    """
    Exception raised when no new chapters are found for a specified domain.

    Args:
        domain (str): The domain where no new chapters were found.

    Example:
        raise NoNewChapterFound(domain)
    """

    def __init__(self, domain: str) -> None:
        """
        Initializes the NoNewChapterFound exception with a message indicating no new chapters were found.

        :param domain: The domain to check for new chapters.
        """
        super().__init__(f"No New Chapters Found! Please confirm that new chapters have been released on domain {domain}")