import asyncio
from Page import Page


class PageQueueHandler:
    def __init__(self) -> None:
        """
        Initializes the PageQueueHandler with an empty asyncio queue.
        """
        self.queue = asyncio.Queue()

    def __str__(self) -> str:
        """
        Returns a string representation of the PageQueueHandler, including the number of pages in the queue.

        :return: A string indicating the number of pages currently in the queue.
        """
        return f"pageQueueHandler: {self.queue.qsize()} pages in queue."

    async def add_page(self, page: Page) -> None:
        """
        Asynchronously adds a Page object to the queue.

        :param page: The Page object to be added to the queue.
        """
        await self.queue.put(page)

    async def get_page(self) -> Page:
        """
        Asynchronously retrieves and removes a Page object from the queue.

        :return: The Page object retrieved from the queue.
        """
        return await self.queue.get()

    async def update_page(self, page: Page) -> None:
        """
        Placeholder method for updating a Page object in the queue.
        This method is currently not implemented.

        :param page: The Page object to be updated.
        """
        # TODO: Implement method
        pass
