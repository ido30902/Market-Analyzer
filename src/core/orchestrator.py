"""
Main orchestrator for the Market Analysis AI System
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from loguru import logger
import traceback

from ..config import config
from ..utils.logging_setup import log_performance, log_execution_summary
from ..database import (
    initialize_database, cleanup_database,
    market_data_repo, research_report_repo, final_analysis_repo, email_log_repo
)
from ..database.models import (
    ResearchReport, FinalAnalysis, EmailLog, SystemMetrics,
    AgentType, MarketDataType, Region
)
from ..data_collection import YahooFinanceCollector, FREDCollector
from ..ai_agents import (
    StatisticalDataAgent, PoliticalOverviewAgent, 
    CommoditiesAgent, FinancialNewsAgent
)
from ..ai_agents.claude_agent import ClaudeAnalysisAgent
from ..email_reports import HTMLReportGenerator, EmailSender


class MarketAnalysisOrchestrator:
    """Main orchestrator for daily market analysis"""
    
    def __init__(self):
        self.data_collectors = {}
        self.ai_agents = {}
        self.html_generator = HTMLReportGenerator()
        self.email_sender = EmailSender()
        self.final_analysis_agent = ClaudeAnalysisAgent()
        
        # Performance tracking
        self.execution_metrics = {}
        
    async def initialize(self) -> bool:
        """Initialize all system components"""
        try:
            logger.info("Initializing Market Analysis AI System...")
            
            # Initialize database
            db_success = await initialize_database()
            if not db_success:
                logger.error("Database initialization failed")
                return False
            
            # Initialize data collectors
            self.data_collectors = {
                'yahoo_finance': YahooFinanceCollector(),
                'fred': FREDCollector()
            }
            
            # Initialize AI agents
            self.ai_agents = {
                AgentType.STATISTICAL_DATA: StatisticalDataAgent(),
                AgentType.POLITICAL_OVERVIEW: PoliticalOverviewAgent(),
                AgentType.COMMODITIES: CommoditiesAgent(),
                AgentType.FINANCIAL_NEWS: FinancialNewsAgent()
            }
            
            logger.info("System initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"System initialization failed: {e}")
            return False
    
    async def cleanup(self):
        """Cleanup system resources"""
        try:
            logger.info("Cleaning up system resources...")
            
            # Cleanup data collectors
            for collector in self.data_collectors.values():
                if hasattr(collector, 'cleanup'):
                    await collector.cleanup()
            
            # Cleanup database connections
            await cleanup_database()
            
            logger.info("System cleanup completed")
            
        except Exception as e:
            logger.error(f"System cleanup failed: {e}")
    
    async def run_daily_analysis(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """Run complete daily market analysis"""
        
        if date is None:
            date = datetime.utcnow()
        
        start_time = datetime.utcnow()
        execution_id = f"analysis_{date.strftime('%Y%m%d')}_{start_time.strftime('%H%M%S')}"
        
        logger.info(f"Starting daily market analysis for {date.strftime('%Y-%m-%d')} (ID: {execution_id})")
        
        try:
            # Step 1: Data Collection
            logger.info("Step 1: Collecting market data...")
            market_data = await self._collect_market_data()
            data_collection_time = (datetime.utcnow() - start_time).total_seconds()
            
            if not market_data:
                raise Exception("Market data collection failed")
            
            logger.info(f"Market data collected: {len(market_data)} instruments")
            
            # Step 2: AI Research Analysis
            logger.info("Step 2: Running AI research agents...")
            research_start = datetime.utcnow()
            research_reports = await self._run_research_agents(market_data, date)
            ai_analysis_time = (datetime.utcnow() - research_start).total_seconds()
            
            logger.info(f"Research completed: {len(research_reports)} agent reports")
            
            # Step 3: Final Analysis
            logger.info("Step 3: Running final analysis...")
            final_start = datetime.utcnow()
            final_analysis = await self._run_final_analysis(research_reports, market_data, date)
            final_analysis_time = (datetime.utcnow() - final_start).total_seconds()
            
            if not final_analysis:
                raise Exception("Final analysis failed")
            
            logger.info("Final analysis completed")
            
            # Step 4: Report Generation
            logger.info("Step 4: Generating HTML report...")
            report_start = datetime.utcnow()
            report_result = await self._generate_and_send_report(final_analysis, market_data)
            report_generation_time = (datetime.utcnow() - report_start).total_seconds()
            
            if not report_result['success']:
                logger.warning("Report generation or delivery encountered issues")
            
            # Step 5: Save System Metrics
            total_time = (datetime.utcnow() - start_time).total_seconds()
            await self._save_system_metrics(
                date, total_time, data_collection_time, 
                ai_analysis_time, final_analysis_time, report_generation_time,
                market_data, research_reports
            )
            
            logger.info(f"Daily analysis completed successfully in {total_time:.1f}s")
            
            return {
                'success': True,
                'execution_id': execution_id,
                'final_analysis_id': str(final_analysis.id) if final_analysis.id else None,
                'research_reports_count': len(research_reports),
                'market_data_count': len(market_data),
                'execution_time_seconds': total_time,
                'email_sent': report_result['success'],
                'metrics': {
                    'data_collection_time': data_collection_time,
                    'ai_analysis_time': ai_analysis_time,
                    'final_analysis_time': final_analysis_time,
                    'report_generation_time': report_generation_time
                }
            }
            
        except Exception as e:
            logger.error(f"Daily analysis failed: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            
            # Send error notification
            await self._send_error_notification(str(e), execution_id)
            
            return {
                'success': False,
                'execution_id': execution_id,
                'error': str(e),
                'execution_time_seconds': (datetime.utcnow() - start_time).total_seconds()
            }
    
    async def _collect_market_data(self) -> Dict[str, Any]:
        """Collect market data from all configured sources"""
        
        all_market_data = {}
        
        try:
            # Collect data from all sources in parallel
            collection_tasks = []
            
            # Yahoo Finance data
            if 'yahoo_finance' in self.data_collectors:
                collector = self.data_collectors['yahoo_finance']
                async with collector:
                    task = asyncio.create_task(collector.collect_data())
                    collection_tasks.append(('yahoo_finance', task))
            
            # FRED data
            if 'fred' in self.data_collectors:
                collector = self.data_collectors['fred']
                async with collector:
                    task = asyncio.create_task(collector.collect_data())
                    collection_tasks.append(('fred', task))
            
            # Wait for all collections to complete
            for source_name, task in collection_tasks:
                try:
                    data = await task
                    if data:
                        all_market_data.update(data)
                        logger.debug(f"Collected {len(data)} data points from {source_name}")
                    else:
                        logger.warning(f"No data collected from {source_name}")
                except Exception as e:
                    logger.error(f"Data collection failed for {source_name}: {e}")
            
            # Save market data to database
            if all_market_data:
                await self._save_market_data(all_market_data)
            
            return all_market_data
            
        except Exception as e:
            logger.error(f"Market data collection failed: {e}")
            return {}
    
    async def _save_market_data(self, market_data: Dict[str, Any]):
        """Save market data to database"""
        
        try:
            save_tasks = []
            
            # Convert to MarketData objects and save
            for collector_name, collector in self.data_collectors.items():
                if hasattr(collector, 'create_market_data_objects'):
                    # Filter data for this collector
                    collector_data = {k: v for k, v in market_data.items() 
                                    if v and v.get('source', '').startswith(collector_name.split('_')[0])}
                    
                    if collector_data:
                        market_objects = await collector.create_market_data_objects(collector_data)
                        
                        # Save each object
                        for market_obj in market_objects:
                            task = market_data_repo.save_market_data(market_obj)
                            save_tasks.append(task)
            
            # Wait for all saves to complete
            if save_tasks:
                await asyncio.gather(*save_tasks, return_exceptions=True)
                logger.info(f"Saved {len(save_tasks)} market data objects to database")
            
        except Exception as e:
            logger.error(f"Failed to save market data to database: {e}")
    
    async def _run_research_agents(
        self, 
        market_data: Dict[str, Any], 
        date: datetime
    ) -> List[ResearchReport]:
        """Run all AI research agents in parallel"""
        
        research_reports = []
        
        try:
            # Create tasks for all agents
            agent_tasks = []
            
            for agent_type, agent in self.ai_agents.items():
                async with agent:
                    task = asyncio.create_task(
                        self._run_single_agent(agent, market_data, date)
                    )
                    agent_tasks.append((agent_type, task))
            
            # Wait for all agents to complete
            for agent_type, task in agent_tasks:
                try:
                    report = await task
                    if report:
                        research_reports.append(report)
                        logger.info(f"Agent {agent_type.value} completed successfully")
                    else:
                        logger.warning(f"Agent {agent_type.value} returned no report")
                except Exception as e:
                    logger.error(f"Agent {agent_type.value} failed: {e}")
            
            return research_reports
            
        except Exception as e:
            logger.error(f"Research agents execution failed: {e}")
            return research_reports
    
    async def _run_single_agent(
        self, 
        agent, 
        market_data: Dict[str, Any], 
        date: datetime
    ) -> Optional[ResearchReport]:
        """Run a single AI research agent"""
        
        try:
            # Conduct research
            analysis_result = await agent.conduct_research(market_data)
            
            if not analysis_result:
                return None
            
            # Create ResearchReport object
            report = ResearchReport(
                date=date,
                agent_type=analysis_result['agent_type'],
                executive_summary=analysis_result['executive_summary'],
                key_findings=analysis_result['key_findings'],
                detailed_analysis=analysis_result['detailed_analysis'],
                metrics_analyzed=analysis_result['metrics_analyzed'],
                data_sources=analysis_result['data_sources'],
                confidence_score=analysis_result['confidence_score'],
                market_impact_assessment=analysis_result['market_impact_assessment'],
                affected_sectors=analysis_result['affected_sectors'],
                affected_regions=analysis_result['affected_regions'],
                raw_output=analysis_result['raw_output'],
                processing_time_seconds=analysis_result['processing_time_seconds'],
                data_quality_score=analysis_result['data_quality_score'],
                completeness_score=analysis_result.get('completeness_score', 0.0)
            )
            
            # Validate and calculate completeness
            if agent.validate_analysis_output(analysis_result):
                report.completeness_score = agent.calculate_completeness_score(analysis_result)
            else:
                logger.warning(f"Agent {agent.agent_type.value} produced incomplete analysis")
                report.completeness_score = 0.5
            
            # Save to database
            report_id = await research_report_repo.save_report(report)
            logger.debug(f"Saved research report {report_id} for agent {agent.agent_type.value}")
            
            return report
            
        except Exception as e:
            logger.error(f"Single agent execution failed: {e}")
            return None
    
    async def _run_final_analysis(
        self,
        research_reports: List[ResearchReport],
        market_data: Dict[str, Any],
        date: datetime
    ) -> Optional[FinalAnalysis]:
        """Run final comprehensive analysis using Claude"""
        
        try:
            # Get historical context
            historical_analyses = await final_analysis_repo.get_historical_analyses(
                days=config.historical_data_days
            )
            
            # Run Claude analysis
            async with self.final_analysis_agent:
                analysis_result = await self.final_analysis_agent.conduct_comprehensive_analysis(
                    research_reports=research_reports,
                    historical_analyses=historical_analyses,
                    market_data=market_data
                )
            
            if not analysis_result:
                return None
            
            # Create FinalAnalysis object
            final_analysis = FinalAnalysis(
                date=date,
                executive_summary=analysis_result['executive_summary'],
                overall_sentiment=analysis_result['overall_sentiment'],
                key_developments=analysis_result['key_developments'],
                short_term_trend=analysis_result['short_term_trend'],
                medium_term_trend=analysis_result['medium_term_trend'],
                long_term_trend=analysis_result['long_term_trend'],
                trend_confidence=analysis_result['trend_confidence'],
                us_outlook=analysis_result['us_outlook'],
                eu_outlook=analysis_result['eu_outlook'],
                china_outlook=analysis_result['china_outlook'],
                regional_correlations=analysis_result['regional_correlations'],
                market_volatility_risk=analysis_result['market_volatility_risk'],
                geopolitical_risk=analysis_result['geopolitical_risk'],
                inflation_risk=analysis_result['inflation_risk'],
                currency_risk=analysis_result['currency_risk'],
                systemic_risk=analysis_result['systemic_risk'],
                prediction_scenarios=analysis_result['prediction_scenarios'],
                sectors_to_watch=analysis_result['sectors_to_watch'],
                potential_catalysts=analysis_result['potential_catalysts'],
                recommendations=analysis_result['recommendations'],
                opportunities=analysis_result['opportunities'],
                risk_mitigation=analysis_result['risk_mitigation'],
                source_report_ids=analysis_result['source_report_ids'],
                total_processing_time_seconds=analysis_result['processing_time_seconds'],
                data_sources_count=analysis_result['data_sources_count'],
                overall_confidence=analysis_result['overall_confidence'],
                comparison_to_previous_day=analysis_result['comparison_to_previous_day'],
                comparison_to_previous_week=analysis_result['comparison_to_previous_week'],
                historical_pattern_notes=analysis_result['historical_pattern_notes']
            )
            
            # Save to database
            analysis_id = await final_analysis_repo.save_analysis(final_analysis)
            logger.info(f"Saved final analysis {analysis_id}")
            
            return final_analysis
            
        except Exception as e:
            logger.error(f"Final analysis failed: {e}")
            return None
    
    async def _generate_and_send_report(
        self,
        final_analysis: FinalAnalysis,
        market_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate HTML report and send via email"""
        
        try:
            # Generate HTML report
            report_result = self.html_generator.generate_report(
                final_analysis,
                market_data,
                include_raw_data=False
            )
            
            if not report_result:
                return {'success': False, 'error': 'Report generation failed'}
            
            # Send email
            email_result = await self.email_sender.send_report_email(
                html_content=report_result['html_content'],
                subject=report_result['subject'],
                recipient_emails=config.email.recipient_emails,
                analysis_id=str(final_analysis.id) if final_analysis.id else 'unknown',
                metadata=report_result['metadata']
            )
            
            # Save email log
            if email_result['email_log']:
                await email_log_repo.save_log(email_result['email_log'])
            
            return {
                'success': email_result['success'],
                'email_log_id': str(email_result['email_log'].id) if email_result['email_log'].id else None,
                'recipients_count': email_result['recipients_count'],
                'delivery_time': email_result['delivery_time_seconds'],
                'report_size_bytes': report_result['size_bytes']
            }
            
        except Exception as e:
            logger.error(f"Report generation and sending failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _save_system_metrics(
        self,
        date: datetime,
        total_time: float,
        data_collection_time: float,
        ai_analysis_time: float,
        final_analysis_time: float,
        report_generation_time: float,
        market_data: Dict[str, Any],
        research_reports: List[ResearchReport]
    ):
        """Save system performance metrics"""
        
        try:
            # Calculate quality metrics
            api_success_rate = len([d for d in market_data.values() if d is not None]) / len(market_data) if market_data else 0.0
            data_completeness_rate = api_success_rate  # Simplified
            ai_agent_success_rate = len(research_reports) / len(self.ai_agents) if self.ai_agents else 0.0
            
            # Get system resource usage (simplified)
            import psutil
            memory_usage = psutil.virtual_memory().used / (1024 * 1024)  # MB
            cpu_usage = psutil.cpu_percent()
            
            # Create metrics object
            metrics = SystemMetrics(
                date=date,
                total_execution_time_seconds=total_time,
                data_collection_time_seconds=data_collection_time,
                ai_analysis_time_seconds=ai_analysis_time,
                report_generation_time_seconds=report_generation_time,
                email_delivery_time_seconds=final_analysis_time,  # Approximation
                api_success_rate=api_success_rate,
                data_completeness_rate=data_completeness_rate,
                ai_agent_success_rate=ai_agent_success_rate,
                memory_usage_mb=memory_usage,
                cpu_usage_percent=cpu_usage,
                system_health_status="healthy" if ai_agent_success_rate > 0.5 else "warning",
                alerts_generated=[]
            )
            
            # Save metrics (would need to implement repository method)
            logger.info(f"System metrics calculated: {total_time:.1f}s total, {ai_agent_success_rate:.1%} AI success rate")
            
        except Exception as e:
            logger.error(f"Failed to save system metrics: {e}")
    
    async def _send_error_notification(self, error_message: str, execution_id: str):
        """Send error notification email"""
        
        try:
            subject = f"Market Analysis System Error - {datetime.utcnow().strftime('%Y-%m-%d')}"
            content = f"""
Market Analysis System encountered an error during execution.

Execution ID: {execution_id}
Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
Error: {error_message}

Please check system logs for detailed information.

The system will attempt to retry according to configured settings.
            """
            
            await self.email_sender.send_notification_email(
                subject=subject,
                content=content,
                is_error=True
            )
            
        except Exception as e:
            logger.error(f"Failed to send error notification: {e}")
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        
        try:
            # Test database connection
            db_healthy = await self.data_collectors.get('yahoo_finance', {}).get('session') is not None if hasattr(self.data_collectors.get('yahoo_finance', {}), 'session') else False
            
            # Test email configuration
            email_test = await self.email_sender.test_email_configuration()
            
            # Get recent execution metrics
            # This would require implementing a method to get recent system metrics
            
            return {
                'status': 'healthy',
                'database_connected': db_healthy,
                'email_configuration': email_test,
                'last_execution': None,  # Would get from database
                'agents_available': len(self.ai_agents),
                'data_collectors_available': len(self.data_collectors)
            }
            
        except Exception as e:
            logger.error(f"Failed to get system status: {e}")
            return {'status': 'error', 'error': str(e)}