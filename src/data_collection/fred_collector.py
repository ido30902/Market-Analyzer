"""
FRED (Federal Reserve Economic Data) collector for economic indicators
"""

from fredapi import Fred
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from loguru import logger
import pandas as pd
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .base_collector import BaseDataCollector
from ..database.models import MarketData, MarketDataType, Region
from ..config import config


class FREDCollector(BaseDataCollector):
    """Collects economic data from FRED API"""
    
    SERIES_MAPPING = {
        # US Economic Indicators
        "CPIAUCSL": {"name": "US CPI", "type": MarketDataType.INFLATION, "region": Region.US, "unit": "Index"},
        "CPILFESL": {"name": "US Core CPI", "type": MarketDataType.INFLATION, "region": Region.US, "unit": "Index"},
        "PCEPI": {"name": "US PCE Price Index", "type": MarketDataType.INFLATION, "region": Region.US, "unit": "Index"},
        "FEDFUNDS": {"name": "Federal Funds Rate", "type": MarketDataType.INTEREST_RATE, "region": Region.US, "unit": "Percent"},
        "DFF": {"name": "Effective Federal Funds Rate", "type": MarketDataType.INTEREST_RATE, "region": Region.US, "unit": "Percent"},
        "UNRATE": {"name": "US Unemployment Rate", "type": MarketDataType.EMPLOYMENT, "region": Region.US, "unit": "Percent"},
        "PAYEMS": {"name": "US Nonfarm Payrolls", "type": MarketDataType.EMPLOYMENT, "region": Region.US, "unit": "Thousands"},
        
        # US Treasury Rates
        "DGS3MO": {"name": "3-Month Treasury", "type": MarketDataType.INTEREST_RATE, "region": Region.US, "unit": "Percent"},
        "DGS2": {"name": "2-Year Treasury", "type": MarketDataType.INTEREST_RATE, "region": Region.US, "unit": "Percent"},
        "DGS10": {"name": "10-Year Treasury", "type": MarketDataType.INTEREST_RATE, "region": Region.US, "unit": "Percent"},
        "DGS30": {"name": "30-Year Treasury", "type": MarketDataType.INTEREST_RATE, "region": Region.US, "unit": "Percent"},
        
        # US Economic Activity
        "GDP": {"name": "US GDP", "type": MarketDataType.STOCK_INDEX, "region": Region.US, "unit": "Billions"},
        "INDPRO": {"name": "US Industrial Production", "type": MarketDataType.STOCK_INDEX, "region": Region.US, "unit": "Index"},
        "HOUST": {"name": "US Housing Starts", "type": MarketDataType.STOCK_INDEX, "region": Region.US, "unit": "Thousands"},
        "RRSFS": {"name": "US Retail Sales", "type": MarketDataType.STOCK_INDEX, "region": Region.US, "unit": "Millions"},
        
        # International Data (when available in FRED)
        "CPGRLE01EZQ659N": {"name": "Eurozone CPI", "type": MarketDataType.INFLATION, "region": Region.EU, "unit": "Growth Rate"},
        "IR3TIB01EZM156N": {"name": "Eurozone 3M Rate", "type": MarketDataType.INTEREST_RATE, "region": Region.EU, "unit": "Percent"},
        "LRUNTTTTEZM156S": {"name": "Eurozone Unemployment", "type": MarketDataType.EMPLOYMENT, "region": Region.EU, "unit": "Percent"},
        
        # Currency and International
        "DEXUSEU": {"name": "USD/EUR Exchange Rate", "type": MarketDataType.CURRENCY, "region": Region.GLOBAL, "unit": "USD per EUR"},
        "DEXCHUS": {"name": "CNY/USD Exchange Rate", "type": MarketDataType.CURRENCY, "region": Region.GLOBAL, "unit": "CNY per USD"},
        
        # Commodities
        "GOLDAMGBD228NLBM": {"name": "Gold Price London", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL, "unit": "USD per Ounce"},
        "DCOILWTICO": {"name": "WTI Oil Price", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL, "unit": "USD per Barrel"},
    }
    
    def __init__(self):
        super().__init__("fred")
        
        if not config.api.fred_api_key:
            logger.warning("FRED API key not configured - FRED data collection will be disabled")
            self.fred_client = None
        else:
            self.fred_client = Fred(api_key=config.api.fred_api_key)
        
        self.executor = ThreadPoolExecutor(max_workers=3)
    
    async def collect_data(self, series_ids: Optional[List[str]] = None, **kwargs) -> Dict[str, Any]:
        """Collect economic data for specified series"""
        
        if not self.fred_client:
            logger.warning("FRED client not initialized - skipping FRED data collection")
            return {}
        
        if series_ids is None:
            series_ids = list(self.SERIES_MAPPING.keys())
        
        logger.info(f"Collecting FRED data for {len(series_ids)} series")
        
        # Check cache first
        cache_key = self.generate_cache_key("economic_data", {"series": "_".join(series_ids)})
        cached_data = await self.get_cached_response(cache_key, max_age_hours=config.cache_duration_hours)
        
        if cached_data:
            logger.info("Using cached FRED data")
            return cached_data
        
        # Collect data in parallel
        tasks = []
        for series_id in series_ids:
            task = asyncio.create_task(self._collect_series_data(series_id))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        collected_data = {}
        successful_count = 0
        
        for series_id, result in zip(series_ids, results):
            if isinstance(result, Exception):
                logger.error(f"Failed to collect data for {series_id}: {result}")
                collected_data[series_id] = None
            else:
                collected_data[series_id] = result
                if result:
                    successful_count += 1
        
        logger.info(f"Successfully collected data for {successful_count}/{len(series_ids)} series")
        
        # Cache the results
        await self.cache_response(cache_key, collected_data)
        
        return collected_data
    
    async def _collect_series_data(self, series_id: str) -> Optional[Dict[str, Any]]:
        """Collect data for a single FRED series"""
        try:
            # Run FRED API call in thread pool since it's blocking
            loop = asyncio.get_event_loop()
            series_data = await loop.run_in_executor(
                self.executor,
                self._fetch_series_data,
                series_id
            )
            
            if series_data is not None:
                return self.parse_response(series_data, series_id)
            
            return None
            
        except Exception as e:
            logger.error(f"Error collecting FRED data for {series_id}: {e}")
            return None
    
    def _fetch_series_data(self, series_id: str) -> Optional[Dict[str, Any]]:
        """Fetch series data using FRED API (blocking operation)"""
        try:
            # Get the last 2 years of data for trend analysis
            end_date = datetime.now()
            start_date = end_date - timedelta(days=730)  # 2 years
            
            # Get the data
            data = self.fred_client.get_series(
                series_id,
                start=start_date,
                end=end_date
            )
            
            if data.empty:
                logger.warning(f"No data available for FRED series {series_id}")
                return None
            
            # Get the latest value
            latest_value = data.iloc[-1]
            latest_date = data.index[-1]
            
            # Calculate previous values for comparison
            previous_values = self._calculate_previous_values(data)
            
            # Get series info
            try:
                series_info = self.fred_client.get_series_info(series_id)
            except:
                series_info = pd.Series({'title': series_id, 'units': 'Unknown'})
            
            return {
                'series_id': series_id,
                'latest_value': latest_value,
                'latest_date': latest_date,
                'previous_values': previous_values,
                'series_info': series_info.to_dict(),
                'raw_data': data.tail(365).to_dict()  # Last year of data
            }
            
        except Exception as e:
            logger.error(f"FRED API error for {series_id}: {e}")
            return None
    
    def _calculate_previous_values(self, data: pd.Series) -> Dict[str, Optional[float]]:
        """Calculate previous values for comparison"""
        if len(data) < 2:
            return {
                'previous_observation': None,
                'previous_month': None,
                'previous_quarter': None,
                'previous_year': None
            }
        
        try:
            # Previous observation
            previous_observation = data.iloc[-2] if len(data) >= 2 else None
            
            # Previous month (approximately 30 days ago)
            month_ago = data.index[-1] - timedelta(days=30)
            previous_month = None
            month_data = data[data.index <= month_ago]
            if not month_data.empty:
                previous_month = month_data.iloc[-1]
            
            # Previous quarter (approximately 90 days ago)
            quarter_ago = data.index[-1] - timedelta(days=90)
            previous_quarter = None
            quarter_data = data[data.index <= quarter_ago]
            if not quarter_data.empty:
                previous_quarter = quarter_data.iloc[-1]
            
            # Previous year (approximately 365 days ago)
            year_ago = data.index[-1] - timedelta(days=365)
            previous_year = None
            year_data = data[data.index <= year_ago]
            if not year_data.empty:
                previous_year = year_data.iloc[-1]
            
            return {
                'previous_observation': float(previous_observation) if previous_observation is not None else None,
                'previous_month': float(previous_month) if previous_month is not None else None,
                'previous_quarter': float(previous_quarter) if previous_quarter is not None else None,
                'previous_year': float(previous_year) if previous_year is not None else None
            }
            
        except Exception as e:
            logger.error(f"Error calculating previous values: {e}")
            return {
                'previous_observation': None,
                'previous_month': None,
                'previous_quarter': None,
                'previous_year': None
            }
    
    def parse_response(self, response: Dict[str, Any], series_id: str) -> Dict[str, Any]:
        """Parse FRED response into standardized format"""
        
        if series_id not in self.SERIES_MAPPING:
            logger.warning(f"Unknown series mapping for {series_id}")
            series_info = {"name": series_id, "type": MarketDataType.STOCK_INDEX, "region": Region.US, "unit": "Unknown"}
        else:
            series_info = self.SERIES_MAPPING[series_id]
        
        latest_value = response['latest_value']
        previous_values = response['previous_values']
        
        # Map FRED previous values to our standard format
        mapped_previous = {
            'previous_day': previous_values['previous_observation'],  # Most recent observation
            'previous_week': previous_values['previous_observation'],  # Same as day for economic data
            'previous_month': previous_values['previous_month'],
            'previous_year': previous_values['previous_year']
        }
        
        # Calculate changes
        changes = self.calculate_changes(latest_value, mapped_previous)
        
        # Extract additional info
        info = response.get('series_info', {})
        units = info.get('units', series_info.get('unit', 'Unknown'))
        
        return {
            'symbol': series_id,
            'name': series_info['name'],
            'data_type': series_info['type'],
            'region': series_info['region'],
            'current_value': float(latest_value),
            'previous_day_value': mapped_previous['previous_day'],
            'previous_week_value': mapped_previous['previous_week'],
            'previous_month_value': mapped_previous['previous_month'],
            'previous_year_value': mapped_previous['previous_year'],
            'unit': units,
            'source': 'fred_api',
            'raw_data': response,
            **changes
        }
    
    async def create_market_data_objects(self, collected_data: Dict[str, Any]) -> List[MarketData]:
        """Convert collected data to MarketData objects"""
        
        market_data_objects = []
        current_time = datetime.utcnow()
        
        for series_id, data in collected_data.items():
            if data is None:
                continue
            
            try:
                market_data = MarketData(
                    date=current_time,
                    symbol=data['symbol'],
                    name=data['name'],
                    data_type=data['data_type'],
                    region=data['region'],
                    current_value=data['current_value'],
                    previous_day_value=data.get('previous_day_value'),
                    previous_week_value=data.get('previous_week_value'),
                    previous_month_value=data.get('previous_month_value'),
                    previous_year_value=data.get('previous_year_value'),
                    daily_change=data.get('previous_day_change'),
                    daily_change_percent=data.get('previous_day_change_percent'),
                    weekly_change=data.get('previous_week_change'),
                    weekly_change_percent=data.get('previous_week_change_percent'),
                    monthly_change=data.get('previous_month_change'),
                    monthly_change_percent=data.get('previous_month_change_percent'),
                    yearly_change=data.get('previous_year_change'),
                    yearly_change_percent=data.get('previous_year_change_percent'),
                    unit=data.get('unit'),
                    source=data['source'],
                    raw_data=data.get('raw_data')
                )
                
                market_data_objects.append(market_data)
                
            except Exception as e:
                logger.error(f"Failed to create MarketData object for {series_id}: {e}")
        
        logger.info(f"Created {len(market_data_objects)} FRED MarketData objects")
        return market_data_objects
    
    async def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)