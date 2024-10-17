from sqlite3 import DatabaseError

import motor.motor_asyncio
import os
from typing import Optional, List, Union


class DatabaseHandler:
    """
    A handler for interacting with a MongoDB database using Motor (async MongoDB driver).

    Attributes:
        client (AsyncIOMotorClient): The MongoDB client.
        db (AsyncIOMotorDatabase): The specific database within MongoDB.
        collection (AsyncIOMotorCollection): The collection used for storing and querying data.
    """
    
    def __init__(self, database_name: str):
        """
        Initialize the DatabaseHandler.

        Args:
            database_name (str): The name of the database to connect to.
        """
        self.client = motor.motor_asyncio.AsyncIOMotorClient(os.getenv("MONGO_CONN_STR"))
        self.db = self.client[database_name]
        self.collection = self.db["data"]

    async def insert(self, data: dict) -> None:
        """
        Insert a document into the collection.

        Args:
            data (dict): The data to insert.
        """
        await self.collection.insert_one(data)

    async def find(self, query: dict) -> List[dict]:
        """
        Find all documents matching the query.

        Args:
            query (dict): The query to filter documents.

        Returns:
            List[dict]: A list of documents that match the query.
        """
        cursor = self.collection.find(query)
        return await cursor.to_list(length=None)

    async def find_one(self, query: dict) -> Optional[dict[str, str]]:
        """
        Find a single document matching the query.

        Args:
            query (dict): The query to filter documents.

        Returns:
            Optional[dict[str, str]]: A dictionary representing the document or None if not found.
        """
        return await self.collection.find_one(query)

    async def update(self, query: dict, data: dict) -> None:
        """
        Update a document matching the query.

        Args:
            query (dict): The query to filter the document to update.
            data (dict): The data to update the document with.
        """
        await self.collection.update_one(query, {"$set": data})

    async def delete(self, query: dict) -> None:
        """
        Delete a document matching the query.

        Args:
            query (dict): The query to filter the document to delete.
        """
        await self.collection.delete_one(query)

    async def delete_all(self) -> None:
        """
        Delete all documents in the collection.
        """
        await self.collection.delete_many({})

    async def drop(self) -> None:
        """
        Drop the entire collection.
        """
        await self.collection.drop()

    async def close(self) -> None:
        """
        Close the database connection.
        """
        self.client.close()

    async def db_recreation(self, db = "TheDatabaseName"):
        client = self.client
        db = db

        try:
            await client.drop_database(db)
        except DatabaseError:
            await client.create_database(db)

    async def get_all_novels(self, only_titles: bool = False, filters: dict = None) -> Union[List[dict], List[str]]:
        """
        Retrieves all novels, optionally only fetching the titles and allowing for filters.

        Args:
            only_titles (bool): Whether to return only the titles of the novels.
            filters (dict): Optional filters to apply when retrieving novels.

        Returns:
            List[dict]: A list of novels or novel titles.
        """
        filters = filters or {}
        projection = {"title": 1} if only_titles else None

        cursor = self.collection.find(filters, projection)
        novels = await cursor.to_list(length=None)

        if only_titles:
            return [novel['title'] for novel in novels]

        return novels