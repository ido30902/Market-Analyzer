"""
MongoDB connection and database management
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from loguru import logger

from ..config import config
from .models import (
    MarketData, ResearchReport, FinalAnalysis, EmailLog, SystemMetrics,
    BaseDocument, PyObjectId
)


class DatabaseManager:
    """Manages MongoDB connections and operations"""
    
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.database: Optional[AsyncIOMotorDatabase] = None
        self.connected: bool = False
        
    async def connect(self) -> bool:
        """Establish database connection"""
        try:
            self.client = AsyncIOMotorClient(
                config.database.mongodb_url,
                serverSelectionTimeoutMS=config.database.server_selection_timeout,
                connectTimeoutMS=config.database.connection_timeout
            )
            
            # Test connection
            await self.client.admin.command('ping')
            
            self.database = self.client[config.database.database_name]
            self.connected = True
            
            # Create indexes
            await self._create_indexes()
            
            logger.info(f"Connected to MongoDB: {config.database.database_name}")
            return True
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self.connected = False
            return False
    
    async def disconnect(self):
        """Close database connection"""
        if self.client:
            self.client.close()
            self.connected = False
            logger.info("Disconnected from MongoDB")
    
    async def _create_indexes(self):
        """Create database indexes for optimal performance"""
        
        # Market data indexes
        market_data = self.get_collection("market_data")
        await market_data.create_index([("date", -1), ("symbol", 1)])
        await market_data.create_index([("data_type", 1), ("region", 1)])
        await market_data.create_index([("symbol", 1), ("date", -1)])
        
        # Research reports indexes
        research_reports = self.get_collection("research_reports")
        await research_reports.create_index([("date", -1), ("agent_type", 1)])
        await research_reports.create_index([("agent_type", 1)])
        
        # Final analyses indexes
        final_analyses = self.get_collection("final_analyses")
        await final_analyses.create_index([("date", -1)])
        await final_analyses.create_index([("overall_sentiment", 1)])
        
        # Email logs indexes
        email_logs = self.get_collection("email_logs")
        await email_logs.create_index([("date", -1), ("status", 1)])
        await email_logs.create_index([("analysis_id", 1)])
        
        # System metrics indexes
        system_metrics = self.get_collection("system_metrics")
        await system_metrics.create_index([("date", -1)])
        
        logger.info("Database indexes created successfully")
    
    def get_collection(self, collection_name: str) -> AsyncIOMotorCollection:
        """Get a collection by name"""
        if not self.connected or not self.database:
            raise RuntimeError("Database not connected")
        return self.database[collection_name]
    
    async def health_check(self) -> bool:
        """Check database health"""
        try:
            if not self.connected:
                return False
            await self.client.admin.command('ping')
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False


class MarketDataRepository:
    """Repository for market data operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    @property
    def collection(self) -> AsyncIOMotorCollection:
        return self.db_manager.get_collection(config.database.market_data_collection)
    
    async def save_market_data(self, market_data: MarketData) -> str:
        """Save market data document"""
        try:
            result = await self.collection.insert_one(market_data.dict(by_alias=True))
            logger.debug(f"Saved market data: {market_data.symbol} for {market_data.date}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Failed to save market data: {e}")
            raise
    
    async def get_latest_data(self, symbol: str, days: int = 30) -> List[MarketData]:
        """Get latest market data for a symbol"""
        try:
            cursor = self.collection.find(
                {"symbol": symbol},
                sort=[("date", -1)],
                limit=days
            )
            
            documents = await cursor.to_list(length=days)
            return [MarketData(**doc) for doc in documents]
        except Exception as e:
            logger.error(f"Failed to get market data for {symbol}: {e}")
            return []
    
    async def get_data_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime,
        symbols: Optional[List[str]] = None
    ) -> List[MarketData]:
        """Get market data within date range"""
        try:
            query = {
                "date": {
                    "$gte": start_date,
                    "$lte": end_date
                }
            }
            
            if symbols:
                query["symbol"] = {"$in": symbols}
            
            cursor = self.collection.find(query, sort=[("date", -1)])
            documents = await cursor.to_list(length=None)
            return [MarketData(**doc) for doc in documents]
        except Exception as e:
            logger.error(f"Failed to get market data by date range: {e}")
            return []


class ResearchReportRepository:
    """Repository for research report operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    @property
    def collection(self) -> AsyncIOMotorCollection:
        return self.db_manager.get_collection(config.database.research_reports_collection)
    
    async def save_report(self, report: ResearchReport) -> str:
        """Save research report"""
        try:
            result = await self.collection.insert_one(report.dict(by_alias=True))
            logger.debug(f"Saved research report: {report.agent_type} for {report.date}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Failed to save research report: {e}")
            raise
    
    async def get_reports_by_date(self, date: datetime) -> List[ResearchReport]:
        """Get all research reports for a specific date"""
        try:
            # Get reports for the same day
            start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = start_date + timedelta(days=1)
            
            cursor = self.collection.find({
                "date": {
                    "$gte": start_date,
                    "$lt": end_date
                }
            })
            
            documents = await cursor.to_list(length=None)
            return [ResearchReport(**doc) for doc in documents]
        except Exception as e:
            logger.error(f"Failed to get research reports for {date}: {e}")
            return []
    
    async def get_latest_reports(self, days: int = 7) -> List[ResearchReport]:
        """Get latest research reports"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            cursor = self.collection.find(
                {"date": {"$gte": cutoff_date}},
                sort=[("date", -1)]
            )
            
            documents = await cursor.to_list(length=None)
            return [ResearchReport(**doc) for doc in documents]
        except Exception as e:
            logger.error(f"Failed to get latest research reports: {e}")
            return []


class FinalAnalysisRepository:
    """Repository for final analysis operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    @property
    def collection(self) -> AsyncIOMotorCollection:
        return self.db_manager.get_collection(config.database.final_analyses_collection)
    
    async def save_analysis(self, analysis: FinalAnalysis) -> str:
        """Save final analysis"""
        try:
            result = await self.collection.insert_one(analysis.dict(by_alias=True))
            logger.info(f"Saved final analysis for {analysis.date}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Failed to save final analysis: {e}")
            raise
    
    async def get_analysis_by_date(self, date: datetime) -> Optional[FinalAnalysis]:
        """Get final analysis for a specific date"""
        try:
            start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = start_date + timedelta(days=1)
            
            document = await self.collection.find_one({
                "date": {
                    "$gte": start_date,
                    "$lt": end_date
                }
            })
            
            if document:
                return FinalAnalysis(**document)
            return None
        except Exception as e:
            logger.error(f"Failed to get final analysis for {date}: {e}")
            return None
    
    async def get_historical_analyses(self, days: int = 7) -> List[FinalAnalysis]:
        """Get historical final analyses"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            cursor = self.collection.find(
                {"date": {"$gte": cutoff_date}},
                sort=[("date", -1)]
            )
            
            documents = await cursor.to_list(length=None)
            return [FinalAnalysis(**doc) for doc in documents]
        except Exception as e:
            logger.error(f"Failed to get historical analyses: {e}")
            return []


class EmailLogRepository:
    """Repository for email log operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    @property
    def collection(self) -> AsyncIOMotorCollection:
        return self.db_manager.get_collection(config.database.email_logs_collection)
    
    async def save_log(self, email_log: EmailLog) -> str:
        """Save email log"""
        try:
            result = await self.collection.insert_one(email_log.dict(by_alias=True))
            logger.debug(f"Saved email log for {email_log.date}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Failed to save email log: {e}")
            raise
    
    async def update_delivery_status(
        self, 
        log_id: str, 
        status: str, 
        error_message: Optional[str] = None
    ):
        """Update email delivery status"""
        try:
            update_data = {
                "status": status,
                "updated_at": datetime.utcnow(),
                "delivery_attempts": {"$inc": 1}
            }
            
            if status == "sent":
                update_data["sent_at"] = datetime.utcnow()
            
            if error_message:
                update_data["error_message"] = error_message
            
            await self.collection.update_one(
                {"_id": PyObjectId(log_id)},
                {"$set": update_data}
            )
            logger.debug(f"Updated email log {log_id} status to {status}")
        except Exception as e:
            logger.error(f"Failed to update email log status: {e}")
            raise


# Global database manager instance
db_manager = DatabaseManager()

# Repository instances
market_data_repo = MarketDataRepository(db_manager)
research_report_repo = ResearchReportRepository(db_manager)
final_analysis_repo = FinalAnalysisRepository(db_manager)
email_log_repo = EmailLogRepository(db_manager)


async def initialize_database():
    """Initialize database connection and repositories"""
    success = await db_manager.connect()
    if success:
        logger.info("Database initialized successfully")
    else:
        logger.error("Failed to initialize database")
    return success


async def cleanup_database():
    """Cleanup database connections"""
    await db_manager.disconnect()