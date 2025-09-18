"""
Yahoo Finance data collector for market data
"""

import yfinance as yf
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from loguru import logger
import pandas as pd
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .base_collector import BaseDataCollector
from ..database.models import MarketData, MarketDataType, Region


class YahooFinanceCollector(BaseDataCollector):
    """Collects market data from Yahoo Finance"""
    
    SYMBOL_MAPPING = {
        # Stock Indices
        "^GSPC": {"name": "S&P 500", "type": MarketDataType.STOCK_INDEX, "region": Region.US},
        "^DJI": {"name": "Dow Jones", "type": MarketDataType.STOCK_INDEX, "region": Region.US},
        "^IXIC": {"name": "NASDAQ", "type": MarketDataType.STOCK_INDEX, "region": Region.US},
        "^SX5E": {"name": "EURO STOXX 50", "type": MarketDataType.STOCK_INDEX, "region": Region.EU},
        "^FTSE": {"name": "FTSE 100", "type": MarketDataType.STOCK_INDEX, "region": Region.EU},
        "^GDAXI": {"name": "DAX", "type": MarketDataType.STOCK_INDEX, "region": Region.EU},
        "000001.SS": {"name": "Shanghai Composite", "type": MarketDataType.STOCK_INDEX, "region": Region.CHINA},
        "399001.SZ": {"name": "Shenzhen Component", "type": MarketDataType.STOCK_INDEX, "region": Region.CHINA},
        
        # Volatility Indices
        "^VIX": {"name": "VIX", "type": MarketDataType.VOLATILITY, "region": Region.US},
        "^V2TX": {"name": "VSTOXX", "type": MarketDataType.VOLATILITY, "region": Region.EU},
        
        # Currencies
        "EURUSD=X": {"name": "EUR/USD", "type": MarketDataType.CURRENCY, "region": Region.GLOBAL},
        "GBPUSD=X": {"name": "GBP/USD", "type": MarketDataType.CURRENCY, "region": Region.GLOBAL},
        "USDJPY=X": {"name": "USD/JPY", "type": MarketDataType.CURRENCY, "region": Region.GLOBAL},
        "USDCNY=X": {"name": "USD/CNY", "type": MarketDataType.CURRENCY, "region": Region.GLOBAL},
        "EURCNY=X": {"name": "EUR/CNY", "type": MarketDataType.CURRENCY, "region": Region.GLOBAL},
        
        # Commodities
        "GC=F": {"name": "Gold", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "SI=F": {"name": "Silver", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "CL=F": {"name": "Crude Oil WTI", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "BZ=F": {"name": "Brent Oil", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "NG=F": {"name": "Natural Gas", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "HG=F": {"name": "Copper", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "ZW=F": {"name": "Wheat", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "ZC=F": {"name": "Corn", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
        "KC=F": {"name": "Coffee", "type": MarketDataType.COMMODITY, "region": Region.GLOBAL},
    }
    
    def __init__(self):
        super().__init__("yahoo_finance")
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def collect_data(self, symbols: Optional[List[str]] = None, **kwargs) -> Dict[str, Any]:
        """Collect market data for specified symbols"""
        
        if symbols is None:
            symbols = list(self.SYMBOL_MAPPING.keys())
        
        logger.info(f"Collecting Yahoo Finance data for {len(symbols)} symbols")
        
        # Check cache first
        cache_key = self.generate_cache_key("market_data", {"symbols": "_".join(symbols)})
        cached_data = await self.get_cached_response(cache_key, max_age_hours=config.cache_duration_hours)
        
        if cached_data:
            logger.info("Using cached Yahoo Finance data")
            return cached_data
        
        # Collect data in parallel
        tasks = []
        for symbol in symbols:
            task = asyncio.create_task(self._collect_symbol_data(symbol))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        collected_data = {}
        successful_count = 0
        
        for symbol, result in zip(symbols, results):
            if isinstance(result, Exception):
                logger.error(f"Failed to collect data for {symbol}: {result}")
                collected_data[symbol] = None
            else:
                collected_data[symbol] = result
                if result:
                    successful_count += 1
        
        logger.info(f"Successfully collected data for {successful_count}/{len(symbols)} symbols")
        
        # Cache the results
        await self.cache_response(cache_key, collected_data)
        
        return collected_data
    
    async def _collect_symbol_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Collect data for a single symbol"""
        try:
            # Run yfinance in thread pool since it's blocking
            loop = asyncio.get_event_loop()
            ticker_data = await loop.run_in_executor(
                self.executor, 
                self._fetch_ticker_data, 
                symbol
            )
            
            if ticker_data:
                return self.parse_response(ticker_data, symbol)
            
            return None
            
        except Exception as e:
            logger.error(f"Error collecting data for {symbol}: {e}")
            return None
    
    def _fetch_ticker_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Fetch ticker data using yfinance (blocking operation)"""
        try:
            ticker = yf.Ticker(symbol)
            
            # Get current price and info
            info = ticker.info
            hist = ticker.history(period="2y", interval="1d")
            
            if hist.empty:
                logger.warning(f"No historical data for {symbol}")
                return None
            
            # Get the latest price
            latest_price = hist['Close'].iloc[-1]
            
            # Calculate previous values for comparison
            previous_values = self._calculate_previous_values(hist)
            
            return {
                'symbol': symbol,
                'current_price': latest_price,
                'previous_values': previous_values,
                'info': info,
                'raw_hist': hist.tail(365).to_dict()  # Last year of data
            }
            
        except Exception as e:
            logger.error(f"yfinance error for {symbol}: {e}")
            return None
    
    def _calculate_previous_values(self, hist: pd.DataFrame) -> Dict[str, Optional[float]]:
        """Calculate previous day, week, month, year values"""
        if len(hist) < 2:
            return {
                'previous_day': None,
                'previous_week': None,
                'previous_month': None,
                'previous_year': None
            }
        
        try:
            current_price = hist['Close'].iloc[-1]
            
            # Previous day (1 day ago)
            previous_day = hist['Close'].iloc[-2] if len(hist) >= 2 else None
            
            # Previous week (7 days ago, or closest available)
            week_idx = min(7, len(hist) - 1)
            previous_week = hist['Close'].iloc[-week_idx-1] if len(hist) > week_idx else None
            
            # Previous month (30 days ago, or closest available)
            month_idx = min(30, len(hist) - 1)
            previous_month = hist['Close'].iloc[-month_idx-1] if len(hist) > month_idx else None
            
            # Previous year (365 days ago, or closest available)
            year_idx = min(365, len(hist) - 1)
            previous_year = hist['Close'].iloc[-year_idx-1] if len(hist) > year_idx else None
            
            return {
                'previous_day': float(previous_day) if previous_day is not None else None,
                'previous_week': float(previous_week) if previous_week is not None else None,
                'previous_month': float(previous_month) if previous_month is not None else None,
                'previous_year': float(previous_year) if previous_year is not None else None
            }
            
        except Exception as e:
            logger.error(f"Error calculating previous values: {e}")
            return {
                'previous_day': None,
                'previous_week': None,
                'previous_month': None,
                'previous_year': None
            }
    
    def parse_response(self, response: Dict[str, Any], symbol: str) -> Dict[str, Any]:
        """Parse Yahoo Finance response into standardized format"""
        
        if symbol not in self.SYMBOL_MAPPING:
            logger.warning(f"Unknown symbol mapping for {symbol}")
            symbol_info = {"name": symbol, "type": MarketDataType.STOCK_INDEX, "region": Region.GLOBAL}
        else:
            symbol_info = self.SYMBOL_MAPPING[symbol]
        
        current_price = response['current_price']
        previous_values = response['previous_values']
        
        # Calculate changes
        changes = self.calculate_changes(current_price, previous_values)
        
        # Extract additional info
        info = response.get('info', {})
        currency = info.get('currency', 'USD')
        
        return {
            'symbol': symbol,
            'name': symbol_info['name'],
            'data_type': symbol_info['type'],
            'region': symbol_info['region'],
            'current_value': float(current_price),
            'previous_day_value': previous_values['previous_day'],
            'previous_week_value': previous_values['previous_week'],
            'previous_month_value': previous_values['previous_month'],
            'previous_year_value': previous_values['previous_year'],
            'currency': currency,
            'source': 'yahoo_finance',
            'raw_data': response,
            **changes
        }
    
    async def create_market_data_objects(self, collected_data: Dict[str, Any]) -> List[MarketData]:
        """Convert collected data to MarketData objects"""
        
        market_data_objects = []
        current_time = datetime.utcnow()
        
        for symbol, data in collected_data.items():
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
                    currency=data.get('currency'),
                    source=data['source'],
                    raw_data=data.get('raw_data')
                )
                
                market_data_objects.append(market_data)
                
            except Exception as e:
                logger.error(f"Failed to create MarketData object for {symbol}: {e}")
        
        logger.info(f"Created {len(market_data_objects)} MarketData objects")
        return market_data_objects
    
    async def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)