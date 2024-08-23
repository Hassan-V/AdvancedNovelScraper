import asyncio
from datetime import datetime
from time import sleep

from NovelScraper.DatabaseHandler import DatabaseHandler
from NovelScraper.Novel import Novel


async def main():

    new_novel = await Novel.create("Horror Story")
    print(new_novel)


if __name__ == '__main__':
    asyncio.run(main())
