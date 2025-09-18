#!/usr/bin/env python3
"""
MongoDB setup script for Market Analysis AI System
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.database import initialize_database, db_manager
from src.config import config
from loguru import logger


async def setup_mongodb():
    """Setup MongoDB database and collections"""
    
    print("=== MongoDB Setup for Market Analysis AI System ===")
    
    try:
        # Initialize database connection
        print(f"Connecting to MongoDB: {config.database.mongodb_url}")
        print(f"Database: {config.database.database_name}")
        
        success = await initialize_database()
        
        if not success:
            print("❌ Failed to connect to MongoDB")
            return False
        
        print("✅ Connected to MongoDB successfully")
        
        # Test database operations
        print("\nTesting database operations...")
        
        # Check if collections exist or create them
        collections = await db_manager.database.list_collection_names()
        print(f"Existing collections: {collections}")
        
        required_collections = [
            config.database.market_data_collection,
            config.database.research_reports_collection,
            config.database.final_analyses_collection,
            config.database.email_logs_collection
        ]
        
        for collection_name in required_collections:
            if collection_name not in collections:
                # Create collection with a sample document and remove it
                collection = db_manager.database[collection_name]
                await collection.insert_one({"_setup": True})
                await collection.delete_one({"_setup": True})
                print(f"✅ Created collection: {collection_name}")
            else:
                print(f"✅ Collection exists: {collection_name}")
        
        # Test health check
        health = await db_manager.health_check()
        if health:
            print("✅ Database health check passed")
        else:
            print("❌ Database health check failed")
            return False
        
        print("\n=== MongoDB Setup Complete ===")
        print("The database is ready for the Market Analysis AI System.")
        
        await db_manager.disconnect()
        return True
        
    except Exception as e:
        print(f"❌ MongoDB setup failed: {e}")
        return False


async def cleanup_old_data():
    """Cleanup old data (optional maintenance)"""
    
    print("\n=== Cleaning up old data ===")
    
    try:
        # This is a placeholder for data cleanup
        # You can implement retention policies here
        
        from datetime import datetime, timedelta
        
        # Example: Remove market data older than 1 year
        cutoff_date = datetime.utcnow() - timedelta(days=365)
        
        market_data_collection = db_manager.get_collection(config.database.market_data_collection)
        result = await market_data_collection.delete_many({
            "date": {"$lt": cutoff_date}
        })
        
        print(f"Removed {result.deleted_count} old market data records")
        
        # Example: Remove old email logs (older than 3 months)
        email_cutoff = datetime.utcnow() - timedelta(days=90)
        
        email_logs_collection = db_manager.get_collection(config.database.email_logs_collection)
        result = await email_logs_collection.delete_many({
            "date": {"$lt": email_cutoff}
        })
        
        print(f"Removed {result.deleted_count} old email log records")
        
        print("✅ Data cleanup completed")
        
    except Exception as e:
        print(f"❌ Data cleanup failed: {e}")


def main():
    """Main setup function"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="MongoDB setup for Market Analysis AI")
    parser.add_argument("--cleanup", action="store_true", help="Also cleanup old data")
    parser.add_argument("--test-only", action="store_true", help="Only test connection")
    
    args = parser.parse_args()
    
    try:
        if args.test_only:
            print("Testing MongoDB connection...")
            success = asyncio.run(test_connection())
        else:
            success = asyncio.run(setup_mongodb())
            
            if success and args.cleanup:
                asyncio.run(cleanup_old_data())
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        print("\nSetup interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Setup error: {e}")
        sys.exit(1)


async def test_connection():
    """Test MongoDB connection only"""
    
    try:
        success = await initialize_database()
        
        if success:
            print("✅ MongoDB connection successful")
            health = await db_manager.health_check()
            
            if health:
                print("✅ Database health check passed")
            else:
                print("❌ Database health check failed")
                
            await db_manager.disconnect()
            return health
        else:
            print("❌ MongoDB connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False


if __name__ == "__main__":
    main()