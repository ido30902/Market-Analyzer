"""
Base data collector class for all data sources
"""

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from loguru import logger
import aiohttp
from aiofiles import open as aio_open
import json
import os

from ..config import config


class BaseDataCollector(ABC):
    """Abstract base class for data collectors"""
    
    def __init__(self, name: str):
        self.name = name
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache_dir = "cache"
        self.rate_limit_delay = config.api.api_request_delay
        
        # Ensure cache directory exists
        os.makedirs(self.cache_dir, exist_ok=True)
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    @abstractmethod
    async def collect_data(self, symbols: List[str], **kwargs) -> Dict[str, Any]:
        """Collect data for given symbols"""
        pass
    
    @abstractmethod
    def parse_response(self, response: Any, symbol: str) -> Dict[str, Any]:
        """Parse API response into standardized format"""
        pass
    
    async def make_request(
        self, 
        url: str, 
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make HTTP request with error handling and rate limiting"""
        
        if not self.session:
            raise RuntimeError("Session not initialized. Use async context manager.")
        
        try:
            # Rate limiting
            await asyncio.sleep(self.rate_limit_delay)
            
            logger.debug(f"Making request to: {url}")
            
            async with self.session.get(url, params=params, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"HTTP {response.status} for {url}: {await response.text()}")
                    return None
                    
        except asyncio.TimeoutError:
            logger.error(f"Timeout for request: {url}")
            return None
        except Exception as e:
            logger.error(f"Request failed for {url}: {e}")
            return None
    
    async def cache_response(self, key: str, data: Dict) -> None:
        """Cache API response"""
        try:
            cache_file = os.path.join(self.cache_dir, f"{key}.json")
            async with aio_open(cache_file, 'w') as f:
                await f.write(json.dumps({
                    'timestamp': datetime.utcnow().isoformat(),
                    'data': data
                }))
            logger.debug(f"Cached response for key: {key}")
        except Exception as e:
            logger.error(f"Failed to cache response: {e}")
    
    async def get_cached_response(self, key: str, max_age_hours: int = 1) -> Optional[Dict]:
        """Get cached response if still valid"""
        try:
            cache_file = os.path.join(self.cache_dir, f"{key}.json")
            
            if not os.path.exists(cache_file):
                return None
            
            async with aio_open(cache_file, 'r') as f:
                content = await f.read()
                cached_data = json.loads(content)
            
            # Check if cache is still valid
            cached_time = datetime.fromisoformat(cached_data['timestamp'])
            if datetime.utcnow() - cached_time < timedelta(hours=max_age_hours):
                logger.debug(f"Using cached response for key: {key}")
                return cached_data['data']
            else:
                logger.debug(f"Cache expired for key: {key}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to read cache: {e}")
            return None
    
    def generate_cache_key(self, endpoint: str, params: Dict) -> str:
        """Generate cache key from endpoint and parameters"""
        param_str = "_".join([f"{k}_{v}" for k, v in sorted(params.items())])
        return f"{self.name}_{endpoint}_{param_str}_{datetime.utcnow().strftime('%Y%m%d')}"
    
    async def retry_request(
        self, 
        url: str, 
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        max_retries: int = None
    ) -> Optional[Dict]:
        """Make request with retry logic"""
        
        if max_retries is None:
            max_retries = config.api.max_retries
        
        for attempt in range(max_retries + 1):
            try:
                result = await self.make_request(url, params, headers)
                if result is not None:
                    return result
                
                if attempt < max_retries:
                    wait_time = config.api.retry_delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(f"Request failed, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries + 1})")
                    await asyncio.sleep(wait_time)
                    
            except Exception as e:
                logger.error(f"Request attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    wait_time = config.api.retry_delay * (2 ** attempt)
                    await asyncio.sleep(wait_time)
        
        logger.error(f"All retry attempts failed for {url}")
        return None
    
    def validate_data(self, data: Dict, required_fields: List[str]) -> bool:
        """Validate that response contains required fields"""
        if not isinstance(data, dict):
            return False
        
        for field in required_fields:
            if field not in data:
                logger.warning(f"Missing required field: {field}")
                return False
        
        return True
    
    def calculate_changes(
        self, 
        current: float, 
        previous_values: Dict[str, Optional[float]]
    ) -> Dict[str, Optional[float]]:
        """Calculate percentage changes from previous values"""
        changes = {}
        
        for period, previous in previous_values.items():
            if previous is not None and previous != 0:
                change = ((current - previous) / previous) * 100
                changes[f"{period}_change_percent"] = round(change, 2)
                changes[f"{period}_change"] = round(current - previous, 4)
            else:
                changes[f"{period}_change_percent"] = None
                changes[f"{period}_change"] = None
        
        return changes