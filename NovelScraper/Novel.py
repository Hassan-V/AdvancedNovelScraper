import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse, urljoin

from selenium.webdriver.common.by import By

from NovelScraper import StateUtilities
from NovelScraper.Cleaner import Cleaner
from NovelScraper.ContentSelector import ContentSelector
from NovelScraper.DatabaseHandler import DatabaseHandler
from NovelScraper.Exceptions import InvalidStateError, NoNewChapterFound
from NovelScraper.NovelLogger import NovelLogger
from NovelScraper.Page import Page
from NovelScraper.PageQueueHandler import PageQueueHandler
from NovelScraper.StateUtilities import Status
from NovelScraper.URLFetcher import URLFetcher
from ebooklib import epub
from ebooklib.epub import EpubItem, EpubNav, EpubNcx, EpubHtml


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
                 clean: bool = False, override: bool = False, ignore_current_page: bool = False,
                 starting_chap: int = 1, retries: int = 5) -> None:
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
        self.proxy_list = None
        self.selectors: dict = {
            'url_selector_type': None,
            'url_selector_value': None,
            'content_selector_type': None,
            'content_selector_value': None
        }
        self.start_chapter_number: int = starting_chap
        self.terminate = True
        self.status_code = 0
        self.lock = asyncio.Lock()
        self.checkpoint_increment = True
        self.chapters = []
        self.retries = retries
        self.title: str = title.title()
        self.processed_chapters = 0
        self.batch_size = batch_size
        self.epub_book = epub.EpubBook()
        self.url_of_start_page = url_for_first_page
        self.override = override
        self.end_checkpoint = 0
        self.start_checkpoint = 0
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
        self.driver = None

    async def async_init(self) -> None:
        """
        Performs asynchronous initialization of the Novel instance.
        Configures selectors and cleans data if necessary.
        """
        await self.get_state(self.url_of_start_page)
        self.proxy_list = await self.get_proxies()
        if self.override:
            self.domain = self.get_domain(self.url_of_start_page)
            self.cleaner = Cleaner(self.domain, clean_data=self.clean)
            self.logger = NovelLogger()
            self.timestamp = datetime.now()

    @classmethod
    async def create(cls, title: str, batch_size: int = 150, url_for_first_page: Optional[str] = None,
                     clean: bool = False, override: bool = False, ignore_current_page: bool = False,
                     starting_chapter=1):
        """
        Asynchronously creates and initializes a Novel object.

        Args:
            title (str): The title of the novel.
            batch_size (int): Number of pages to process in one batch.
            url_for_first_page (Optional[str]): The URL of the first page of the novel.
            clean (bool): Determines if data cleaning is enabled.
            override (bool): Determines if existing configurations should be overridden.
            ignore_current_page (bool): Whether to ignore the current page during processing.
            starting_chapter (int): configures the starting chapter number

        Returns:
            Novel: An initialized Novel object.
        """
        self = cls(title, batch_size, url_for_first_page, clean, override, ignore_current_page, starting_chapter)
        await self.async_init()
        self.processed_chapters = len(self.pages)
        self.clean = self.cleaner.clean_data
        if not self.selectors_configured:
            await self.configure_selectors()
        self.processed_chapters = len(self.pages)
        # Convert the list to a set to remove duplicates, then convert back to a list
        self.pages = list(set(self.pages))
        self.sort_pages()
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
            'ignore_current_page': True,
            'selectors': self.selectors,
            'selectors_configured': self.selectors_configured if self.selectors else False,
            'start_checkpoint': self.start_checkpoint,
            'end_checkpoint': self.end_checkpoint,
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
        self.start_checkpoint = data['start_checkpoint'] if 'start_checkpoint' in data else self.start_checkpoint
        self.end_checkpoint = data['end_checkpoint'] if 'end_checkpoint' in data else self.end_checkpoint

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
        self.normalize_selectors()
        self.selectors_configured = True

    async def configure_url_selector(self, depth: int) -> None:
        """
        Configures the URL selector based on the given depth.

        Args:
            depth (int): The depth level for the URL selector configuration.
        """
        url_fetcher = URLFetcher(self.url_of_start_page, self.start_chapter_number, depth=depth, proxies = self.proxy_list)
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

        content_selectors = await ContentSelector(self.url_of_start_page, proxies = self.proxy_list).fetch_content_selector()
        if content_selectors['id']:
            self.selectors['content_selector_type'] = "id"
            self.selectors['content_selector_value'] = content_selectors['id']
        else:
            self.selectors['content_selector_type'] = "class"
            self.selectors['content_selector_value'] = content_selectors['class']

        return

    async def quit(self):
        self.sort_pages()
        await self.db_handler.update({'title': self.title, 'domain': self.domain}, self.to_dict())
        #self.driver.quit()

    async def get_chapter(self, chapter_url, chap_num):
        chapter_number = chap_num
        self.driver.get(chapter_url)
        counter = 1
        retries = self.retries

        #await asyncio.sleep(2)  # Non-blocking 2-second delay

        new_page = None
        next_url = None



        while counter <= retries:
            # Fetch content
            if self.selectors['content_selector_type'].lower() == 'id':
                content_elements = self.driver.find_elements(By.ID, self.selectors['content_selector_value'])
            else:
                content_elements = self.driver.find_elements(By.CLASS_NAME, self.selectors['content_selector_value'])
                #print("news")
                #print(content_elements)

            #for element in content_elements:
            #print(element.text)

            #print(self.driver.page_source)

            content = [element.text for element in content_elements]
            #print(content)

            # Fetch the next URL
            if self.selectors['url_selector_type'].lower() == 'id':
                next_url_elements = self.driver.find_elements(By.ID, self.selectors['url_selector_value'])
            else:
                next_url_elements = self.driver.find_elements(By.CLASS_NAME, self.selectors['url_selector_value'])
                #print(next_url_elements)

            next_url = None
            if next_url_elements:
                next_url_element = next_url_elements[0]
                href = next_url_element.get_attribute('href')
                #print(href)

                # Convert relative URLs to absolute URLs using urljoin
                if href:
                    next_url = urljoin(self.driver.current_url, href)

                if next_url == chapter_url:
                    next_url = None

                if next_url and content:
                    new_page = Page(chapter_url, chapter_number, content)
                    print(new_page)
                    if new_page is not None:
                        return new_page, next_url

                print("Attempt Failed")

            counter+= 1

        return new_page, next_url

    async def get_complete_novel(self, restart: bool = True, clean: bool = True, from_checkpoint: bool = True ) -> None:
        result = None
        self.cleaner.clean_data = clean
        while result is None:
            result = await self.run(restart=restart,continue_from_checkpoint=from_checkpoint )
            self.processed_chapters = len(self.pages)
            self.ignore_current_page = True
            restart = False
            print(result)

        await self.quit()

    async def scrape_novel(self, restart, continue_from_checkpoint: bool=False, start_from_chap: int=None) -> None:
        async with self.lock:

            new_page = None
            print(start_from_chap)
            print(continue_from_checkpoint)
            print("Scraping Start")

            if restart and len(self.pages):
                print("Attempting to get the first page")
                start_page = self.pages[0]
                url = start_page.url
                self.ignore_current_page = False
                self.processed_chapters = 0
                self.start_checkpoint = 0

            elif self.end_checkpoint == 0 or len(self.pages) == 0:
                url = self.url_of_start_page

            elif not continue_from_checkpoint:
                self.sort_pages()
                if start_from_chap is None:
                    start_page = self.pages[-1]
                else:
                    start_page = self.pages[start_from_chap-1]
                url = start_page.url
                print("Ignoring current page", url)
                current_page_number = start_page.serial_tag
                new_page, url = await self.get_chapter(url, current_page_number)
                print(url)
                self.ignore_current_page = False

            else:
                checkpoint = self.last_batch_start_checkpoint()
                start_page = self.pages[checkpoint-1]
                url = start_page.url
                print("Ignoring current page", url)
                current_page_number = self.processed_chapters = start_page.serial_tag
                new_page, url = await self.get_chapter(url, current_page_number)
                self.start_checkpoint = new_page.serial_tag+1
                #print("Unreal Check Point",self.start_checkpoint)
                #print("Very Much Real Check Point",self.start_checkpoint)
                self.ignore_current_page = False
                self.start_checkpoint = new_page.serial_tag


            print("Real Check Point",self.start_checkpoint)

            for i in range(1, self.batch_size + 1):

                if not url:
                    self.ignore_current_page = True
                    break
                current_page_number = self.start_checkpoint + i
                new_page, url = await self.get_chapter(url, current_page_number)

                # Update pages based on serial_tag
                if current_page_number - 1 < len(self.pages):
                    self.pages[current_page_number - 1] = new_page
                else:
                    self.pages.append(new_page)

                # Set the end_checkpoint within the loop itself
                #print(new_page)
                self.end_checkpoint = new_page.serial_tag


            self.ignore_current_page = True
            self.sort_pages()
            #if self.start_checkpoint == 0:
                #self.start_checkpoint = 1
            print("End: ",self.end_checkpoint)
            print("Start: ", self.start_checkpoint)

    def convert_to_ebook_html(self) -> (List[EpubHtml], int):
        try:
            #print(self.start_checkpoint)
            #if self.checkpoint_increment:
                #self.start_checkpoint += 1
                #self.checkpoint_increment = not self.checkpoint_increment
            relevant_pages = [page for page in self.pages if
                              self.start_checkpoint < page.serial_tag <= self.end_checkpoint]
            #print(relevant_pages)

            chapters = []

            if not relevant_pages:
                raise NoNewChapterFound(self.domain)

            for page in relevant_pages:
                # Ensure page.content is handled correctly
                if isinstance(page.content, str):
                    content = page.content
                elif isinstance(page.content, list):
                    content = ''.join(self.cleaner.clean_text(page.content))
                else:
                    content = ''

                epub_page = EpubHtml(
                    title=f'Chapter: {page.serial_tag}',
                    file_name=f'chapter_{page.serial_tag}.xhtml'
                )
                epub_page.content = f'<html><body><h1>Chapter: {page.serial_tag}</h1>{content}</body></html>'
                epub_page.uid = f'chapter_{page.serial_tag}'
                chapters.append(epub_page)


            return chapters

        except NoNewChapterFound:
            print("No new chapters found")
            return 101

    def clean_pages(self, first_url: str) -> None:
        self.url_of_start_page = first_url
        self.start_checkpoint =  0
        self.end_checkpoint = 0
        self.pages = []

    def create_epub(self, output_file_name: str) -> Optional[int]:

        self.epub_book.set_title(self.title)
        self.epub_book.set_language('en')
        self.sort_pages()
        chapters = self.convert_to_ebook_html()

        if isinstance(chapters, int):
            self.status_code = chapters

            return 201

        #print(chapters)
        style = 'BODY {color: white;}'
        nav_css = EpubItem(
            uid="style_nav", file_name="style/nav.css", media_type="text/css", content=style
        )

        self.epub_book.add_item(nav_css)
        self.epub_book.toc = chapters
        self.epub_book.spine = ['nav'] + chapters
        self.epub_book.add_item(EpubNcx())
        for chapter in chapters:
            self.epub_book.add_item(chapter)
        self.epub_book.add_item(self.get_epub_css())
        self.epub_book.add_item(self.get_epub_nav())
        epub.write_epub(output_file_name, self.epub_book, {})
        self.epub_book = epub.EpubBook()

    @staticmethod
    def get_epub_css() -> EpubItem:
        css_content = '''
           body {
               font-family: Arial, sans-serif;
               line-height: 1.6;
               color: black;
           }
           h1, h2 {
               text-align: center;
           }
           '''
        return EpubItem(
            uid="style_css", file_name="style/style.css", media_type="text/css", content=css_content
        )

    @staticmethod
    def get_epub_nav() -> EpubNav:
        nav = EpubNav()
        return nav

    def last_batch_start_checkpoint(self) -> int:
        limit = len(self.pages)
        diff = limit % self.batch_size
        checkpoint = limit - diff
        return checkpoint

    async def run(self, path: str = None, restart=False, continue_from_checkpoint=True, start_from_chap= None) -> Optional[int]:
        try:
            self.sort_pages()
            self.driver = StateUtilities.init_driver(proxies_list = self.proxy_list)
            scrape_task = asyncio.create_task(self.scrape_novel(restart, continue_from_checkpoint, start_from_chap))
            await scrape_task

            epub_path = path if path is not None else f'epub/{self.title}/{self.title} {self.start_checkpoint + 1}-{self.end_checkpoint}.epub'

            # Ensure the directory exists
            epub_dir = Path(epub_path).parent
            if not epub_dir.exists():
                epub_dir.mkdir(parents=True, exist_ok=True)

            result = self.create_epub(epub_path)

            self.sort_pages()
            await self.db_handler.update({'title': self.title, 'domain': self.domain}, self.to_dict())

            if isinstance(result, int):
                return result

            else:
                return None

        except Exception as e:
            print(f"{e}")
        finally:
            self.driver.quit()  # Ensure Firefox is always closed

    @staticmethod
    async def get_proxies():
        return None

    def normalize_selectors(self):
        for selector in self.selectors:
            if " " in self.selectors[selector]:
                new_classes = self.selectors[selector].split(" ")
                self.selectors[selector] = new_classes[1]

    async def add_filter_to_domain(self, domain: str, filter: str) -> None:
        all_novels = await self.db_handler.get_all_novels()
        for novel in all_novels:
            if novel["domain"] == domain:
                updated_novel = Novel(title=novel['title'],url_for_first_page=novel['url_of_start_page'])
                updated_novel.cleaner.matchers.append(filter)
                await updated_novel.quit()

async def main() -> None:
    url = "https://boxnovel.com/novel/as-a-magnate-i-started-checking-in-at-a-convenience-store/chapter-1/"
    novel_title = 'I Started Checking in at a Convenience Store'
    novel1 = await Novel.create(novel_title, batch_size=150, clean=True,url_for_first_page=url)

    #novel1.cleaner.clean_data = True
    #novel1.clean_pages(url)
    #novel1.cleaner.matchers.append("рlease,reading On ΒΟXΝOVEL.ΣʘM")
    #novel1.cleaner.matchers.append("Dịch giả: 549690339")
    #novel1.cleaner.matchers.append("Translator: 549690339")

    await novel1.run()

def print_novel_pages(novel: Novel) -> None:
    for page in novel.pages:
        print(page)

if __name__ == '__main__':
    asyncio.run(main())
