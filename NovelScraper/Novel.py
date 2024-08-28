import asyncio
from datetime import datetime
from os import waitid
from time import sleep
from typing import List, Optional
from urllib.parse import urlparse, urljoin

from selenium.webdriver.common.by import By

from NovelScraper import StateUtilities
from NovelScraper.Cleaner import Cleaner
from NovelScraper.ContentSelector import ContentSelector
from NovelScraper.DatabaseHandler import DatabaseHandler
from NovelScraper.Exceptions import InvalidStateError
from NovelScraper.NovelLogger import NovelLogger
from NovelScraper.Page import Page
from NovelScraper.PageQueueHandler import PageQueueHandler
from NovelScraper.StateUtilities import Status
from NovelScraper.URLFetcher import URLFetcher


class Novel:
    """
    Represents a novel with methods to fetch, parse, and process data from a web novel source.

    Attributes:
        DB_NAME (str): The name of the database.
        title (str): The title of the novel.
        batch_size (int): Number of pages to process in a single batch.
        url_of_start_page (Optional[str]): The URL of the first page of the novel.
        override (bool): Determines whether certain configurations should be overridden.
        clean (bool): Whether to clean the data during processing.
        pages (List[Page]): List of Page objects representing processed chapters.
        logger (NovelLogger): Logger instance for recording the novel's progress.
        domain (str): The domain name of the novel's URL.
        cleaner (Cleaner): Cleaner instance for data cleaning tasks.
        timestamp (datetime): The timestamp of when the Novel instance was created.
        db_handler (DatabaseHandler): Handles database operations for the novel.
        ignore_current_page (bool): Whether to ignore the current page during processing.
        selectors (dict): A dictionary for CSS/HTML selectors used to extract content and URLs.
    """

    DB_NAME = 'TheDatabaseName'

    def __init__(self, title: str, batch_size: int = 150, url_for_first_page: Optional[str] = None,
                 clean: bool = False, override: bool = False, ignore_current_page: bool = False) -> None:
        """
        Initializes a Novel instance.

        Args:
            title (str): The title of the novel.
            batch_size (int): The number of pages to process in one batch.
            url_for_first_page (Optional[str]): The URL of the first page of the novel.
            clean (bool): Determines if data cleaning is enabled.
            override (bool): Determines if existing configurations should be overridden.
            ignore_current_page (bool): Whether to ignore the current page during processing.
        """
        self.selectors: dict = {
            'url_selector_type': None,
            'url_selector_value': None,
            'content_selector_type': None,
            'content_selector_value': None
        }
        self.start_chapter_number: int = 1
        self.terminate = False
        self.title: str = title.title()
        self.processed_chapters = 0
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
        self.ignore_current_page = ignore_current_page
        self.selectors_configured = None
        self.page_queue = PageQueueHandler()
        self.driver = StateUtilities.init_driver()

    async def async_init(self) -> None:
        """
        Performs asynchronous initialization of the Novel instance.
        Configures selectors and cleans data if necessary.
        """
        await self.get_state(self.url_of_start_page)
        if self.override:
            self.domain = self.get_domain(self.url_of_start_page)
            self.cleaner = Cleaner(self.domain, clean_data=self.clean)
            self.logger = NovelLogger()
            self.timestamp = datetime.now()


    @classmethod
    async def create(cls, title: str, batch_size: int = 150, url_for_first_page: Optional[str] = None,
                     clean: bool = False, override: bool = False, ignore_current_page: bool = False):
        """
        Asynchronously creates and initializes a Novel object.

        Args:
            title (str): The title of the novel.
            batch_size (int): Number of pages to process in one batch.
            url_for_first_page (Optional[str]): The URL of the first page of the novel.
            clean (bool): Determines if data cleaning is enabled.
            override (bool): Determines if existing configurations should be overridden.
            ignore_current_page (bool): Whether to ignore the current page during processing.

        Returns:
            Novel: An initialized Novel object.
        """
        self = cls(title, batch_size, url_for_first_page, clean, override, ignore_current_page)
        await self.async_init()
        self.processed_chapters = len(self.pages)
        self.clean = self.cleaner.clean_data
        if not self.selectors_configured:
            await self.configure_selectors()
        return self

    def __str__(self):
        """
        Returns a string representation of the Novel instance.

        Returns:
            str: A string describing the novel.
        """
        return f'\nName: {self.title}\nProcessed Pages: {len(self.pages)}\nFirst URL: {self.url_of_start_page}\nDomain: {self.domain}\nDate Created: {self.timestamp}'

    def __repr__(self):
        """
        Returns the string representation of the Novel instance.

        Returns:
            str: A string describing the novel.
        """
        return self.__str__()

    def sort_pages(self):
        """
        Sorts the pages in ascending order based on their chapter numbers.
        """
        self.pages = sorted(self.pages)

    def to_dict(self) -> dict:
        """
        Converts the Novel instance to a dictionary.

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
            'logger': "self.logger.to_dict()",
            'timestamp': self.timestamp,
            'ignore_current_page': self.ignore_current_page,
            'selectors': self.selectors,
            'selectors_configured': self.selectors_configured if self.selectors else False
        }

    def from_dict(self, data: dict) -> None:
        """
        Populates the Novel instance from a dictionary.

        Args:
            data (dict): A dictionary containing the data to populate the Novel instance.
        """
        self.title = data['title'] if 'title' in data else self.title
        self.batch_size = data['batch_size'] if 'batch_size' in data else self.batch_size
        self.url_of_start_page = data['url_of_start_page'] if 'url_of_start_page' in data else self.url_of_start_page
        self.pages = [Page.from_dict(page) for page in data['pages']] if 'pages' in data else self.pages
        self.cleaner = Cleaner.from_dict(data['cleaner']) if 'cleaner' in data else self.cleaner
        self.domain = data['domain'] if 'domain' in data else self.domain
        self.logger = NovelLogger.from_dict(data['logger']) if 'logger' in data else self.logger
        self.timestamp = data['timestamp'] if 'timestamp' in data else self.timestamp
        self.ignore_current_page = data['ignore_current_page']
        self.selectors = data['selectors'] if 'selectors' in data else self.selectors
        self.selectors_configured = data['selectors_configured'] if 'selectors_configured' in data else False

    @staticmethod
    def get_domain(novel_first_url: str) -> Optional[str]:
        """
        Extracts the domain from a given URL.

        Args:
            novel_first_url (str): The URL from which to extract the domain.

        Returns:
            Optional[str]: The domain if it is successfully extracted, otherwise None.
        """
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
        Validates and ensures an integer input.

        Args:
            _prompt (str): A string prompt for input.

        Returns:
            int: The validated integer input.

        Raises:
            KeyboardInterrupt: If the user decides to quit.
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
        Queries and loads the last state of a novel from the database.

        Args:
            novel_first_url (str, optional): The URL of the novel's first page.

        Returns:
            Status: The status of the novel retrieval (SUCCESS or FAILURE).
        """
        novel_name = self.title
        if not novel_first_url:
            result = await self.db_handler.find_one({'title': self.title})
        else:
            domain = self.domain
            result = await self.db_handler.find_one({'title': novel_name, 'domain': domain})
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
        """
        Registers a novel by inserting its data into the database.

        Raises:
            InvalidStateError: If the novel is not configured correctly.
        """
        if not (self.title and self.url_of_start_page and self.batch_size):
            raise InvalidStateError(
                f"Title: {self.title}, URL: {self.url_of_start_page}, Batch Size: {self.batch_size} may not be configured correctly")
        else:
            await self.db_handler.insert(self.to_dict())

    async def configure_selectors(self, depth: int = 1) -> None:
        """
        Configures the URL and content selectors for the novel.

        Args:
            depth (int): The depth level for the URL selector configuration.
        """
        await self.configure_url_selector(depth)
        await self.configure_content_selector()
        self.selectors_configured = True

    async def configure_url_selector(self, depth: int) -> None:
        """
        Configures the URL selector based on the given depth.

        Args:
            depth (int): The depth level for the URL selector configuration.
        """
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
        """
        Configures the content selector for extracting chapter content.
        """
        content_selectors = await ContentSelector(self.url_of_start_page).fetch_content_selector()
        if content_selectors['id']:
            self.selectors['content_selector_type'] = "id"
            self.selectors['content_selector_value'] = content_selectors['id']
        else:
            self.selectors['content_selector_type'] = "class"
            self.selectors['content_selector_value'] = content_selectors['class']

        return

    async def quit(self):
        await self.db_handler.update({'title':self.title, 'domain': self.domain},self.to_dict())
        self.driver.quit()
        self.sort_pages()

    async def get_chapter(self, chapter_url, chap_num):
        chapter_number = chap_num
        self.driver.get(chapter_url)

        # Fetch content
        if self.selectors['content_selector_type'].lower() == 'id':
            content_elements = self.driver.find_elements(By.ID, self.selectors['content_selector_value'])
            print('id works')
        else:
            content_elements = self.driver.find_elements(By.CLASS_NAME, self.selectors['content_selector_value'])
            print([element.text for element in content_elements])
            print('class works')

        #for element in content_elements:
            #print(element.text)
        print()

        content = [element.text for element in content_elements]

        # Fetch next URL
        if self.selectors['url_selector_type'].lower() == 'id':
            next_url_elements = self.driver.find_elements(By.ID, self.selectors['url_selector_value'])
        else:
            next_url_elements = self.driver.find_elements(By.CLASS_NAME, self.selectors['url_selector_value'])

        next_url = None
        if next_url_elements:
            next_url_element = next_url_elements[0]
            href = next_url_element.get_attribute('href')

            # Convert relative URLs to absolute URLs using urljoin
            if href:
                next_url = urljoin(self.driver.current_url, href)

        print([element.text for element in next_url_elements])
        new_page = Page(chapter_url, chapter_number, content)
        return new_page, next_url

    async def scrape_handler(self):
        url = self.pages[-1].url
        for i in range(1, self.batch_size + 1):
            current_page_number = self.processed_chapters + i
            new_page, url = await self.get_chapter(url, current_page_number)
            await self.page_queue.add_page(new_page)

    async def clean_and_structure(self):
        page = await self.page_queue.get_page()
        cleaned_content = self.cleaner.clean_text(page.content)
        self.pages.append(page)

    async def single_scraper(self):
        print("Scraping Start")
        url = self.pages[-1].url if len(self.pages) > 0 else self.url_of_start_page
        if len(self.pages) != 0 and self.ignore_current_page and url:
            current_page_number = self.processed_chapters + 1
            new_page, url = await self.get_chapter(url, current_page_number)
            self.ignore_current_page = False

        for i in range(1,self.batch_size+1):
            if not url:
                self.ignore_current_page = True
                break
            print(f'Hello: {i}')
            current_page_number = self.processed_chapters + i
            new_page, url = await self.get_chapter(url,current_page_number)
            #await self.page_queue.add_page(new_page)
            self.pages.append(new_page)
        self.terminate = True

    async def parallel_cleaner(self):
        print("Cleaning and Structure")
        while not self.terminate:
            if self.page_queue.queue.qsize() > 0 and self.clean:
                page = await self.page_queue.get_page()
                cleaned_content = self.cleaner.clean_text(page.content)
                page.content = cleaned_content
                self.pages.append(page)
            else:
                sleep(2)


async def main() -> None:
    novel_url = "https://boxnovel.vip/novel/necromancer-of-the-shadows/chapter-1-what-do-you-want-to-sacrifice"
    novel_title = 'Necromancer of the shadows'
    novel1 = await Novel.create(novel_title, url_for_first_page=novel_url,batch_size=50)
    print(novel1.selectors)
    await novel1.single_scraper()
    await novel1.parallel_cleaner()
    await novel1.quit()
if __name__ == '__main__':
    asyncio.run(main())