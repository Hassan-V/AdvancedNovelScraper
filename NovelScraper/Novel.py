#Novel.py
#import asyncio
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

from NovelScraper import StateUtilities
from NovelScraper.Cleaner import Cleaner
from NovelScraper.ContentSelector import ContentSelector
from NovelScraper.Exceptions import InvalidStateError
from NovelScraper.NovelLogger import NovelLogger
from NovelScraper.StateUtilities import Status
from NovelScraper.DatabaseHandler import DatabaseHandler
from NovelScraper.Page import Page
from NovelScraper.URLFetcher import URLFetcher


class Novel:
    DB_NAME='TheDatabaseName'
    def __init__(self, title: str, batch_size: int = 150, url_for_first_page: Optional[str] = None,
                 clean: bool = False, override: bool = False, ignore_current_page: bool = False) -> None:
        """
        Non-async initialization.
        """
        self.selectors: dict = dict()
        self.start_chapter_number: int = 1
        self.title: str = title.title()
        self.batch_size = batch_size
        self.url_of_start_page = url_for_first_page
        self.override = override
        self.clean = clean
        self.pages: List[Page] = []
        self.logger = NovelLogger()
        self.domain = Novel.get_domain(url_for_first_page)
        self.cleaner = Cleaner(self.domain)
        self.timestamp = datetime.now()
        self.db_handler = DatabaseHandler(Novel.DB_NAME)
        self.driver = StateUtilities.init_driver()
        self.ignore_current_page = ignore_current_page

    async def async_init(self) -> None:
        """
        Async initialization method to be called after the object is created.
        """
        await self.get_state(self.url_of_start_page)
        if self.override:
            self.domain = self.get_domain(self.url_of_start_page)
            self.cleaner = Cleaner(self.domain, clean_data=self.clean)
            self.logger = NovelLogger()
            self.timestamp = datetime.utcnow()

    @classmethod
    async def create(cls, title: str, batch_size: int = 150, url_for_first_page: Optional[str] = None,
                     clean: bool = False, override: bool = False):
        """
        Class method to create and initialize a Novel object asynchronously.
        """
        self = cls(title, batch_size, url_for_first_page, clean, override)
        await self.async_init()
        await self.configure_selectors()
        return self

    def __str__(self):
        return f'\nName: {self.title}\nProcessed Pages: {len(self.pages)}\nFirst URL: {self.url_of_start_page}\nDomain: {self.domain}\nDate Created: {self.timestamp}'

    def __repr__(self):
        return self.__str__()

    def sort_pages(self):
        self.pages = sorted(self.pages)

    def to_dict(self) -> dict:
        """
        Convert the Novel instance into a dictionary.

        Returns:
            dict: A dictionary representation of the Novel instance.
        """
        return {
            'title': self.title,
            'batch_size': self.batch_size,
            'url_of_start_page': self.url_of_start_page,
            'pages': [page.to_dict() for page in self.pages],  # Assuming Page class has a to_dict method
            'cleaner': self.cleaner.to_dict(),  # Assuming Cleaner has an attribute clean_data
            'domain': self.domain,
            'logger': self.logger.to_dict(),
            'timestamp': self.timestamp
        }

    def from_dict(self, data: dict) -> None:
        self.title = data['title'] if 'title' in data else self.title
        self.batch_size = data['batch_size'] if 'batch_size' in data else self.batch_size
        self.url_of_start_page = data['url_of_start_page'] if 'url_of_start_page' in data else self.url_of_start_page
        self.pages = [Page.from_dict(page) for page in data['pages']] if 'pages' in data else self.pages
        self.cleaner = Cleaner.from_dict(data['cleaner']) if 'cleaner' in data else self.cleaner
        self.domain = data['domain'] if 'domain' in data else self.domain
        self.logger = NovelLogger.from_dict(data['logger']) if 'logger' in data else self.logger
        self.timestamp = data['timestamp']  if 'timestamp' in data else self.timestamp

    @staticmethod
    def get_domain(novel_first_url: str) -> Optional[str]:
        try:
            parsed_url = urlparse(novel_first_url)
            domain = parsed_url.netloc
            return domain if domain else None
        except Exception as e:
            print(f"Error parsing URL: {e}")
            return None

    @staticmethod
    def ensure_integer(_prompt: str) -> int:
        """
        Validates and ensures an integer input
        :param _prompt: String prompt for input wrapper
        :return: validated integer
        """
        while True:
            user_input = input(f'{_prompt}: ')
            if user_input.lower() == 'q':
                raise KeyboardInterrupt("User exited input.")
            try:
                return int(user_input)
            except ValueError:
                print("Invalid input. Please enter an integer or 'q' to quit.")

    async def get_state(self, novel_first_url: str = None) -> Status:
        """
        Queries the last state of a novel.
        :param novel_first_url: str, The url of the novel's first page.
        """
        novel_name = self.title
        if not novel_first_url:
            result = await self.db_handler.find_one({'title': self.title})

        else:
            domain = Novel.get_domain(novel_name)
            result = await self.db_handler.find_one({'novel_name': novel_name, 'domain': domain, "novel_first_url": novel_first_url})

        if result:
            self.from_dict(result)
            return Status.SUCCESS
        else:
            if not self.url_of_start_page:
                url = input("Enter The URL for the first Page: ")
                self.url_of_start_page = url
            await self.register_novel()
            return Status.FAILURE

    async def register_novel(self) -> None:
        if not (self.title and self.url_of_start_page and self.batch_size):
            raise InvalidStateError(
                f"Title: {self.title}, URL: {self.url_of_start_page}, Batch Size: {self.batch_size} may not be configured correctly")
        else:
            await self.db_handler.insert(self.to_dict())

    async def configure_selectors(self,depth:int = 1) -> None:
        await self.configure_url_selector(depth)
        await self.configure_content_selector()

    async def configure_url_selector(self, depth:int) -> None:
        url_fetcher = URLFetcher(self.url_of_start_page, self.start_chapter_number, depth=depth)
        data = await url_fetcher.fetch_url()
        if data:
            if data.url_id:
                self.selectors['url_selector_type'] = "id"
                self.selectors['url_selector_value'] = data.url_id
                return
            elif data.url_class:
                self.selectors['url_selector_type'] = "class"
                self.selectors['url_selector_value'] = data.url_class
                return

        await self.configure_url_selector(depth=depth + 1)


    async def configure_content_selector(self) -> None:
        self.selectors['content_selector_type'] = "class"
        self.selectors['content_selector_value'] = await ContentSelector(self.url_of_start_page).fetch_content_selector()

        return

async def main() -> None:
    novel_url= "https://lightnovel.novelupdates.net/book/i-am-the-source-of-darkness-causing-chaos-in-the-eternal-heavens/chapter-1-transmigration-into-xuanhuan-starting-with-canceling-the-engagement"
    novel_title = 'I am the source of darkness'
    novel1 = await Novel.create(novel_title, url_for_first_page=novel_url)
    print(f"    {novel1.selectors}")

if __name__ == '__main__':
    #asyncio.run(main())
    pass