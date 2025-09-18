"""
Market Analysis AI System - Main Entry Point
"""

import asyncio
import argparse
import sys
from datetime import datetime
from pathlib import Path
import signal
from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.config import config, validate_configuration
from src.core import MarketAnalysisScheduler
from src.utils.logging_setup import setup_logging


class MarketAnalysisApp:
    """Main application class"""
    
    def __init__(self):
        self.scheduler = None
        self.running = False
    
    async def initialize(self) -> bool:
        """Initialize the application"""
        try:
            logger.info("=== Market Analysis AI System Starting ===")
            logger.info(f"Version: {config.app_name} v{config.version}")
            
            # Validate configuration
            if not validate_configuration():
                logger.error("Configuration validation failed")
                return False
            
            # Initialize scheduler
            self.scheduler = MarketAnalysisScheduler()
            success = await self.scheduler.initialize()
            
            if success:
                logger.info("Application initialized successfully")
                return True
            else:
                logger.error("Application initialization failed")
                return False
                
        except Exception as e:
            logger.error(f"Application initialization error: {e}")
            return False
    
    async def run_daemon(self):
        """Run as daemon with scheduler"""
        if not await self.initialize():
            return False
        
        try:
            logger.info("Starting scheduler daemon...")
            
            # Start scheduler
            self.scheduler.start()
            self.running = True
            
            # Setup signal handlers
            def signal_handler(signum, frame):
                logger.info(f"Received signal {signum}, shutting down...")
                self.running = False
            
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
            
            logger.info("Market Analysis System is now running")
            logger.info(f"Next execution: {self.scheduler.get_next_execution_time()}")
            
            # Keep running until signal received
            while self.running:
                await asyncio.sleep(1)
            
            logger.info("Shutting down...")
            await self.cleanup()
            return True
            
        except Exception as e:
            logger.error(f"Daemon execution error: {e}")
            await self.cleanup()
            return False
    
    async def run_once(self):
        """Run analysis once and exit"""
        if not await self.initialize():
            return False
        
        try:
            logger.info("Running one-time analysis...")
            
            result = await self.scheduler.run_manual_analysis()
            
            if result['success']:
                logger.info(f"Analysis completed successfully in {result['execution_time_seconds']:.1f}s")
                print(f"✅ Analysis completed successfully")
                print(f"   Execution time: {result['execution_time_seconds']:.1f}s")
                print(f"   Research reports: {result.get('research_reports_count', 0)}")
                print(f"   Market data points: {result.get('market_data_count', 0)}")
                print(f"   Email sent: {'Yes' if result.get('email_sent') else 'No'}")
            else:
                logger.error(f"Analysis failed: {result.get('error', 'Unknown error')}")
                print(f"❌ Analysis failed: {result.get('error', 'Unknown error')}")
                return False
            
            await self.cleanup()
            return True
            
        except Exception as e:
            logger.error(f"One-time analysis error: {e}")
            await self.cleanup()
            return False
    
    async def get_status(self):
        """Get system status"""
        if not await self.initialize():
            return False
        
        try:
            # Get scheduler status
            if self.scheduler:
                status = self.scheduler.get_status()
                
                print("=== Market Analysis System Status ===")
                print(f"Running: {status['running']}")
                print(f"Next execution: {status['next_execution']}")
                print(f"Retry attempts today: {status['retry_attempts_today']}")
                print(f"Scheduled jobs: {status['scheduled_jobs_count']}")
                print(f"Timezone: {status['timezone']}")
                
                if status['last_execution_result']:
                    result = status['last_execution_result']
                    print("\nLast Execution:")
                    print(f"  Success: {result['success']}")
                    print(f"  Time: {result.get('execution_time_seconds', 0):.1f}s")
                    if not result['success']:
                        print(f"  Error: {result.get('error', 'Unknown')}")
                
                # Get orchestrator status
                orchestrator_status = await self.scheduler.orchestrator.get_system_status()
                print("\nSystem Components:")
                print(f"  Database: {'✅' if orchestrator_status.get('database_connected') else '❌'}")
                print(f"  AI Agents: {orchestrator_status.get('agents_available', 0)}")
                print(f"  Data Collectors: {orchestrator_status.get('data_collectors_available', 0)}")
                
                email_config = orchestrator_status.get('email_configuration', {})
                print(f"  Primary SMTP: {'✅' if email_config.get('primary_smtp', {}).get('available') else '❌'}")
                if email_config.get('backup_smtp'):
                    print(f"  Backup SMTP: {'✅' if email_config.get('backup_smtp', {}).get('available') else '❌'}")
            
            await self.cleanup()
            return True
            
        except Exception as e:
            logger.error(f"Status check error: {e}")
            await self.cleanup()
            return False
    
    async def test_config(self):
        """Test configuration and connections"""
        print("=== Testing Market Analysis System Configuration ===")
        
        try:
            # Test basic config
            print(f"✅ Configuration loaded: {config.app_name} v{config.version}")
            
            if not validate_configuration():
                print("❌ Configuration validation failed")
                return False
            print("✅ Configuration validation passed")
            
            # Initialize and test components
            if not await self.initialize():
                print("❌ Component initialization failed")
                return False
            print("✅ Components initialized successfully")
            
            # Test database
            db_status = await self.scheduler.orchestrator.get_system_status()
            if db_status.get('database_connected'):
                print("✅ Database connection successful")
            else:
                print("❌ Database connection failed")
            
            # Test email
            email_test = await self.scheduler.orchestrator.email_sender.test_email_configuration()
            if email_test.get('primary_smtp', {}).get('available'):
                print("✅ Primary SMTP configuration working")
            else:
                print(f"❌ Primary SMTP failed: {email_test.get('primary_smtp', {}).get('error', 'Unknown error')}")
            
            if email_test.get('backup_smtp'):
                if email_test['backup_smtp'].get('available'):
                    print("✅ Backup SMTP configuration working")
                else:
                    print(f"⚠️  Backup SMTP failed: {email_test['backup_smtp'].get('error', 'Unknown error')}")
            
            # Test data collection
            print("\nTesting data collection...")
            market_data = await self.scheduler.orchestrator._collect_market_data()
            if market_data:
                print(f"✅ Market data collection successful: {len(market_data)} data points")
            else:
                print("❌ Market data collection failed")
            
            print("\n=== Configuration Test Complete ===")
            await self.cleanup()
            return True
            
        except Exception as e:
            logger.error(f"Configuration test error: {e}")
            print(f"❌ Configuration test failed: {e}")
            await self.cleanup()
            return False
    
    async def cleanup(self):
        """Cleanup application resources"""
        try:
            if self.scheduler:
                await self.scheduler.cleanup()
            logger.info("Application cleanup completed")
        except Exception as e:
            logger.error(f"Cleanup error: {e}")


def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(description="Market Analysis AI System")
    parser.add_argument(
        "command", 
        choices=["daemon", "run", "status", "test"],
        help="Command to execute"
    )
    parser.add_argument(
        "--config", 
        type=str, 
        help="Path to configuration file (uses .env by default)"
    )
    parser.add_argument(
        "--debug", 
        action="store_true", 
        help="Enable debug mode"
    )
    parser.add_argument(
        "--log-level", 
        choices=["DEBUG", "INFO", "WARNING", "ERROR"], 
        default="INFO",
        help="Set logging level"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level=args.log_level, debug=args.debug)
    
    # Override debug setting if specified
    if args.debug:
        config.debug = True
    
    # Create application
    app = MarketAnalysisApp()
    
    # Run command
    try:
        if args.command == "daemon":
            success = asyncio.run(app.run_daemon())
        elif args.command == "run":
            success = asyncio.run(app.run_once())
        elif args.command == "status":
            success = asyncio.run(app.get_status())
        elif args.command == "test":
            success = asyncio.run(app.test_config())
        else:
            print(f"Unknown command: {args.command}")
            success = False
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()