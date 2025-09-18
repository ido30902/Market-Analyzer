"""
Scheduling system for automated daily market analysis
"""

import asyncio
import schedule
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import pytz
from loguru import logger
import threading
import time

from ..config import config
from .orchestrator import MarketAnalysisOrchestrator


class MarketAnalysisScheduler:
    """Handles automated scheduling of daily market analysis"""
    
    def __init__(self):
        self.orchestrator = MarketAnalysisOrchestrator()
        self.running = False
        self.scheduler_thread = None
        self.timezone = pytz.timezone(config.schedule.timezone)
        
        # Retry tracking
        self.retry_attempts = {}
        self.last_execution_result = None
        
    async def initialize(self) -> bool:
        """Initialize the scheduler and orchestrator"""
        try:
            logger.info("Initializing Market Analysis Scheduler...")
            
            # Initialize orchestrator
            success = await self.orchestrator.initialize()
            if not success:
                logger.error("Orchestrator initialization failed")
                return False
            
            # Setup scheduled jobs
            self._setup_scheduled_jobs()
            
            logger.info("Scheduler initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Scheduler initialization failed: {e}")
            return False
    
    def _setup_scheduled_jobs(self):
        """Setup scheduled jobs using the schedule library"""
        
        # Clear any existing jobs
        schedule.clear()
        
        # Main daily execution
        execution_time = f"{config.schedule.execution_hour:02d}:{config.schedule.execution_minute:02d}"
        
        if config.schedule.run_on_weekends:
            # Run every day
            schedule.every().day.at(execution_time).do(self._trigger_daily_analysis)
            logger.info(f"Scheduled daily analysis for {execution_time} {config.schedule.timezone} (including weekends)")
        else:
            # Run only on weekdays
            schedule.every().monday.at(execution_time).do(self._trigger_daily_analysis)
            schedule.every().tuesday.at(execution_time).do(self._trigger_daily_analysis)
            schedule.every().wednesday.at(execution_time).do(self._trigger_daily_analysis)
            schedule.every().thursday.at(execution_time).do(self._trigger_daily_analysis)
            schedule.every().friday.at(execution_time).do(self._trigger_daily_analysis)
            logger.info(f"Scheduled daily analysis for {execution_time} {config.schedule.timezone} (weekdays only)")
        
        # Health check job (every hour)
        schedule.every().hour.do(self._health_check)
        
        # Cleanup job (daily at midnight)
        schedule.every().day.at("00:00").do(self._daily_cleanup)
    
    def start(self):
        """Start the scheduler in a background thread"""
        if self.running:
            logger.warning("Scheduler is already running")
            return
        
        self.running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("Market Analysis Scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5)
        
        logger.info("Market Analysis Scheduler stopped")
    
    def _run_scheduler(self):
        """Run the scheduler loop in background thread"""
        logger.info("Scheduler loop started")
        
        while self.running:
            try:
                # Run pending scheduled jobs
                schedule.run_pending()
                
                # Sleep for 1 minute
                time.sleep(60)
                
            except Exception as e:
                logger.error(f"Scheduler loop error: {e}")
                time.sleep(60)  # Continue after error
        
        logger.info("Scheduler loop stopped")
    
    def _trigger_daily_analysis(self):
        """Trigger daily analysis (called by scheduler)"""
        logger.info("Scheduled daily analysis triggered")
        
        # Run analysis in new event loop since we're in a thread
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Run the analysis
            result = loop.run_until_complete(self._execute_daily_analysis())
            
            # Store result for monitoring
            self.last_execution_result = result
            
            # Handle retry logic if needed
            if not result['success']:
                self._schedule_retry()
            else:
                # Clear any pending retries on success
                today = datetime.now(self.timezone).strftime('%Y-%m-%d')
                if today in self.retry_attempts:
                    del self.retry_attempts[today]
            
        except Exception as e:
            logger.error(f"Daily analysis execution failed: {e}")
            self._schedule_retry()
        finally:
            loop.close()
    
    async def _execute_daily_analysis(self) -> Dict[str, Any]:
        """Execute daily analysis with error handling"""
        
        current_time = datetime.now(self.timezone)
        
        try:
            logger.info(f"Starting daily analysis execution at {current_time}")
            
            # Run the analysis
            result = await self.orchestrator.run_daily_analysis(current_time)
            
            if result['success']:
                logger.info(f"Daily analysis completed successfully in {result['execution_time_seconds']:.1f}s")
                
                # Send success notification if configured
                await self._send_success_notification(result)
            else:
                logger.error(f"Daily analysis failed: {result.get('error', 'Unknown error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"Daily analysis execution exception: {e}")
            return {
                'success': False,
                'error': str(e),
                'execution_time_seconds': 0
            }
    
    def _schedule_retry(self):
        """Schedule retry attempts for failed executions"""
        
        today = datetime.now(self.timezone).strftime('%Y-%m-%d')
        
        # Initialize retry tracking for today
        if today not in self.retry_attempts:
            self.retry_attempts[today] = 0
        
        self.retry_attempts[today] += 1
        
        # Check if we've exceeded max retry attempts
        if self.retry_attempts[today] > config.schedule.max_retry_attempts:
            logger.error(f"Maximum retry attempts ({config.schedule.max_retry_attempts}) exceeded for {today}")
            return
        
        # Schedule next retry
        retry_time = datetime.now(self.timezone) + timedelta(minutes=config.schedule.retry_interval_minutes)
        
        logger.info(f"Scheduling retry {self.retry_attempts[today]} for {retry_time.strftime('%H:%M')}")
        
        # Add one-time job for retry
        schedule.every().day.at(retry_time.strftime('%H:%M')).do(
            self._retry_analysis
        ).tag(f'retry_{today}_{self.retry_attempts[today]}')
    
    def _retry_analysis(self):
        """Execute retry analysis"""
        logger.info("Executing retry analysis")
        
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Run the analysis
            result = loop.run_until_complete(self._execute_daily_analysis())
            
            # Update result
            self.last_execution_result = result
            
            if not result['success']:
                # Schedule another retry if attempts remain
                self._schedule_retry()
            else:
                # Clear retry tracking on success
                today = datetime.now(self.timezone).strftime('%Y-%m-%d')
                if today in self.retry_attempts:
                    del self.retry_attempts[today]
                
                # Clear retry jobs for today
                schedule.clear(f'retry_{today}')
                
        except Exception as e:
            logger.error(f"Retry analysis failed: {e}")
            self._schedule_retry()
        finally:
            loop.close()
    
    def _health_check(self):
        """Perform hourly health check"""
        logger.debug("Performing health check")
        
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Get system status
            status = loop.run_until_complete(self.orchestrator.get_system_status())
            
            # Log health status
            if status.get('status') == 'healthy':
                logger.debug("System health check: OK")
            else:
                logger.warning(f"System health check: {status}")
                
                # Send alert if system is unhealthy
                loop.run_until_complete(self._send_health_alert(status))
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
        finally:
            loop.close()
    
    def _daily_cleanup(self):
        """Perform daily cleanup tasks"""
        logger.info("Performing daily cleanup")
        
        try:
            # Clear old retry jobs
            yesterday = (datetime.now(self.timezone) - timedelta(days=1)).strftime('%Y-%m-%d')
            schedule.clear(f'retry_{yesterday}')
            
            # Clean up old retry attempts tracking
            cutoff_date = datetime.now(self.timezone) - timedelta(days=7)
            cutoff_str = cutoff_date.strftime('%Y-%m-%d')
            
            keys_to_remove = [key for key in self.retry_attempts.keys() if key < cutoff_str]
            for key in keys_to_remove:
                del self.retry_attempts[key]
            
            logger.debug(f"Cleaned up {len(keys_to_remove)} old retry tracking entries")
            
        except Exception as e:
            logger.error(f"Daily cleanup failed: {e}")
    
    async def _send_success_notification(self, result: Dict[str, Any]):
        """Send success notification if configured"""
        
        # Only send success notifications in debug mode or if explicitly configured
        if not config.debug:
            return
        
        try:
            subject = f"Market Analysis Completed - {datetime.now(self.timezone).strftime('%Y-%m-%d')}"
            content = f"""
Daily market analysis completed successfully.

Execution Time: {result['execution_time_seconds']:.1f} seconds
Research Reports: {result['research_reports_count']}
Market Data Points: {result['market_data_count']}
Email Sent: {'Yes' if result['email_sent'] else 'No'}

System Performance:
- Data Collection: {result['metrics']['data_collection_time']:.1f}s
- AI Analysis: {result['metrics']['ai_analysis_time']:.1f}s
- Final Analysis: {result['metrics']['final_analysis_time']:.1f}s
- Report Generation: {result['metrics']['report_generation_time']:.1f}s

Next scheduled execution: {self.get_next_execution_time()}
            """
            
            await self.orchestrator.email_sender.send_notification_email(
                subject=subject,
                content=content,
                is_error=False
            )
            
        except Exception as e:
            logger.error(f"Failed to send success notification: {e}")
    
    async def _send_health_alert(self, status: Dict[str, Any]):
        """Send health alert notification"""
        
        try:
            subject = f"Market Analysis System Health Alert - {datetime.now(self.timezone).strftime('%Y-%m-%d')}"
            content = f"""
Market Analysis System health check detected issues:

Status: {status.get('status', 'Unknown')}
Database Connected: {status.get('database_connected', 'Unknown')}
Agents Available: {status.get('agents_available', 'Unknown')}
Data Collectors Available: {status.get('data_collectors_available', 'Unknown')}

Error: {status.get('error', 'No specific error')}

Time: {datetime.now(self.timezone).strftime('%Y-%m-%d %H:%M:%S')} {config.schedule.timezone}

Please check system logs for detailed information.
            """
            
            await self.orchestrator.email_sender.send_notification_email(
                subject=subject,
                content=content,
                is_error=True
            )
            
        except Exception as e:
            logger.error(f"Failed to send health alert: {e}")
    
    def get_next_execution_time(self) -> str:
        """Get next scheduled execution time"""
        
        try:
            # Get next job
            next_job = schedule.next_run()
            if next_job:
                # Convert to target timezone
                local_time = next_job.astimezone(self.timezone)
                return local_time.strftime('%Y-%m-%d %H:%M:%S %Z')
            else:
                return "No scheduled jobs"
                
        except Exception as e:
            logger.error(f"Failed to get next execution time: {e}")
            return "Unknown"
    
    def get_status(self) -> Dict[str, Any]:
        """Get scheduler status"""
        
        return {
            'running': self.running,
            'next_execution': self.get_next_execution_time(),
            'last_execution_result': self.last_execution_result,
            'retry_attempts_today': self.retry_attempts.get(
                datetime.now(self.timezone).strftime('%Y-%m-%d'), 0
            ),
            'scheduled_jobs_count': len(schedule.jobs),
            'timezone': config.schedule.timezone
        }
    
    async def run_manual_analysis(self) -> Dict[str, Any]:
        """Run analysis manually (outside of schedule)"""
        
        logger.info("Running manual analysis")
        
        try:
            result = await self._execute_daily_analysis()
            return result
            
        except Exception as e:
            logger.error(f"Manual analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'execution_time_seconds': 0
            }
    
    async def cleanup(self):
        """Cleanup scheduler resources"""
        
        # Stop scheduler
        self.stop()
        
        # Cleanup orchestrator
        await self.orchestrator.cleanup()
        
        # Clear scheduled jobs
        schedule.clear()
        
        logger.info("Scheduler cleanup completed")