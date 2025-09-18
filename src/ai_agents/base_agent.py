"""
Base AI agent class for market research
"""

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Any, Optional
from loguru import logger
import aiohttp
import json

from ..config import config
from ..database.models import AgentType, ConfidenceLevel, RiskLevel, Region


class BaseAIAgent(ABC):
    """Abstract base class for AI research agents"""
    
    def __init__(self, agent_type: AgentType, name: str):
        self.agent_type = agent_type
        self.name = name
        self.session: Optional[aiohttp.ClientSession] = None
        self.rate_limit_delay = config.api.api_request_delay
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    @abstractmethod
    async def conduct_research(self, market_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Conduct research analysis"""
        pass
    
    @abstractmethod
    def create_prompt(self, market_data: Dict[str, Any], **kwargs) -> str:
        """Create AI prompt for analysis"""
        pass
    
    async def make_ai_request(
        self, 
        prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Make request to AI API with error handling"""
        
        if not self.session:
            raise RuntimeError("Session not initialized. Use async context manager.")
        
        try:
            # Rate limiting
            await asyncio.sleep(self.rate_limit_delay)
            
            response = await self._execute_ai_request(prompt, model, max_tokens)
            
            if response:
                logger.debug(f"AI request successful for {self.name}")
                return response
            else:
                logger.error(f"AI request failed for {self.name}")
                return None
                
        except Exception as e:
            logger.error(f"AI request error for {self.name}: {e}")
            return None
    
    @abstractmethod
    async def _execute_ai_request(
        self, 
        prompt: str, 
        model: Optional[str] = None,
        max_tokens: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Execute the actual AI API request (implementation specific)"""
        pass
    
    async def retry_ai_request(
        self, 
        prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        max_retries: int = None
    ) -> Optional[Dict[str, Any]]:
        """Make AI request with retry logic"""
        
        if max_retries is None:
            max_retries = config.api.max_retries
        
        for attempt in range(max_retries + 1):
            try:
                result = await self.make_ai_request(prompt, model, max_tokens)
                if result is not None:
                    return result
                
                if attempt < max_retries:
                    wait_time = config.api.retry_delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(f"AI request failed, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries + 1})")
                    await asyncio.sleep(wait_time)
                    
            except Exception as e:
                logger.error(f"AI request attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    wait_time = config.api.retry_delay * (2 ** attempt)
                    await asyncio.sleep(wait_time)
        
        logger.error(f"All AI retry attempts failed for {self.name}")
        return None
    
    def format_market_data_for_prompt(self, market_data: Dict[str, Any]) -> str:
        """Format market data for inclusion in AI prompts"""
        formatted_sections = []
        
        # Group data by type and region
        data_by_category = {}
        
        for symbol, data in market_data.items():
            if data is None:
                continue
            
            category = f"{data.get('data_type', 'unknown')}_{data.get('region', 'unknown')}"
            if category not in data_by_category:
                data_by_category[category] = []
            
            # Format individual data point
            formatted_item = self._format_data_point(data)
            data_by_category[category].append(formatted_item)
        
        # Create formatted sections
        for category, items in data_by_category.items():
            section_title = category.replace('_', ' ').title()
            formatted_sections.append(f"\n{section_title}:")
            for item in items:
                formatted_sections.append(f"  {item}")
        
        return "\n".join(formatted_sections)
    
    def _format_data_point(self, data: Dict[str, Any]) -> str:
        """Format a single data point for prompts"""
        name = data.get('name', data.get('symbol', 'Unknown'))
        current = data.get('current_value')
        daily_change = data.get('daily_change_percent')
        weekly_change = data.get('weekly_change_percent')
        monthly_change = data.get('monthly_change_percent')
        yearly_change = data.get('yearly_change_percent')
        
        formatted = f"{name}: {current}"
        
        if data.get('unit'):
            formatted += f" {data['unit']}"
        
        changes = []
        if daily_change is not None:
            changes.append(f"1D: {daily_change:+.2f}%")
        if weekly_change is not None:
            changes.append(f"1W: {weekly_change:+.2f}%")
        if monthly_change is not None:
            changes.append(f"1M: {monthly_change:+.2f}%")
        if yearly_change is not None:
            changes.append(f"1Y: {yearly_change:+.2f}%")
        
        if changes:
            formatted += f" ({', '.join(changes)})"
        
        return formatted
    
    def extract_confidence_level(self, analysis_text: str) -> ConfidenceLevel:
        """Extract confidence level from analysis text"""
        text_lower = analysis_text.lower()
        
        if any(word in text_lower for word in ['very high confidence', 'extremely confident', 'very certain']):
            return ConfidenceLevel.VERY_HIGH
        elif any(word in text_lower for word in ['high confidence', 'confident', 'likely']):
            return ConfidenceLevel.HIGH
        elif any(word in text_lower for word in ['medium confidence', 'moderate', 'possibly']):
            return ConfidenceLevel.MEDIUM
        elif any(word in text_lower for word in ['low confidence', 'uncertain', 'unclear']):
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def extract_risk_level(self, analysis_text: str) -> RiskLevel:
        """Extract risk level from analysis text"""
        text_lower = analysis_text.lower()
        
        if any(word in text_lower for word in ['critical risk', 'severe risk', 'extreme risk']):
            return RiskLevel.CRITICAL
        elif any(word in text_lower for word in ['high risk', 'significant risk', 'major risk']):
            return RiskLevel.HIGH
        elif any(word in text_lower for word in ['medium risk', 'moderate risk', 'some risk']):
            return RiskLevel.MEDIUM
        elif any(word in text_lower for word in ['low risk', 'minor risk', 'little risk']):
            return RiskLevel.LOW
        else:
            return RiskLevel.MINIMAL
    
    def extract_key_findings(self, analysis_text: str, max_findings: int = 5) -> List[str]:
        """Extract key findings from analysis text"""
        # Simple extraction based on bullet points or numbered lists
        findings = []
        
        lines = analysis_text.split('\n')
        for line in lines:
            line = line.strip()
            
            # Look for bullet points or numbered items
            if (line.startswith('•') or line.startswith('-') or line.startswith('*') or
                (len(line) > 2 and line[0].isdigit() and line[1] in '.)')):
                
                # Clean up the finding
                cleaned = line.lstrip('•-*0123456789.) ').strip()
                if len(cleaned) > 10:  # Ignore very short findings
                    findings.append(cleaned)
                    
                if len(findings) >= max_findings:
                    break
        
        # If no bullet points found, try to extract sentences with key phrases
        if not findings:
            sentences = analysis_text.replace('\n', ' ').split('.')
            key_phrases = ['significant', 'important', 'notable', 'key', 'major', 'critical']
            
            for sentence in sentences:
                sentence = sentence.strip()
                if (len(sentence) > 20 and 
                    any(phrase in sentence.lower() for phrase in key_phrases)):
                    findings.append(sentence)
                    
                    if len(findings) >= max_findings:
                        break
        
        return findings[:max_findings]
    
    def extract_affected_sectors(self, analysis_text: str) -> List[str]:
        """Extract affected sectors from analysis text"""
        sectors = [
            'Technology', 'Healthcare', 'Financial Services', 'Energy', 'Consumer Goods',
            'Industrial', 'Real Estate', 'Utilities', 'Materials', 'Telecommunications',
            'Transportation', 'Banking', 'Insurance', 'Retail', 'Automotive',
            'Aerospace', 'Defense', 'Commodities', 'Agriculture', 'Mining'
        ]
        
        found_sectors = []
        text_lower = analysis_text.lower()
        
        for sector in sectors:
            if sector.lower() in text_lower:
                found_sectors.append(sector)
        
        return found_sectors
    
    def extract_affected_regions(self, analysis_text: str) -> List[Region]:
        """Extract affected regions from analysis text"""
        region_keywords = {
            Region.US: ['united states', 'america', 'us ', 'usa', 'american'],
            Region.EU: ['europe', 'european', 'eu ', 'eurozone', 'euro area'],
            Region.CHINA: ['china', 'chinese', 'mainland china', 'prc'],
            Region.GLOBAL: ['global', 'worldwide', 'international', 'world']
        }
        
        found_regions = []
        text_lower = analysis_text.lower()
        
        for region, keywords in region_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                found_regions.append(region)
        
        # If no specific regions mentioned, assume global
        if not found_regions:
            found_regions.append(Region.GLOBAL)
        
        return found_regions
    
    def validate_analysis_output(self, analysis: Dict[str, Any]) -> bool:
        """Validate that analysis output contains required fields"""
        required_fields = [
            'executive_summary',
            'key_findings',
            'detailed_analysis',
            'confidence_score',
            'market_impact_assessment'
        ]
        
        for field in required_fields:
            if field not in analysis:
                logger.warning(f"Missing required field in analysis: {field}")
                return False
            
            # Check that strings are not empty
            if isinstance(analysis[field], str) and not analysis[field].strip():
                logger.warning(f"Empty required field in analysis: {field}")
                return False
        
        return True
    
    def calculate_processing_time(self, start_time: datetime) -> float:
        """Calculate processing time in seconds"""
        return (datetime.utcnow() - start_time).total_seconds()
    
    def calculate_data_quality_score(self, market_data: Dict[str, Any]) -> float:
        """Calculate data quality score based on completeness"""
        if not market_data:
            return 0.0
        
        total_symbols = len(market_data)
        valid_symbols = sum(1 for data in market_data.values() if data is not None)
        
        return valid_symbols / total_symbols if total_symbols > 0 else 0.0
    
    def calculate_completeness_score(self, analysis: Dict[str, Any]) -> float:
        """Calculate analysis completeness score"""
        required_fields = [
            'executive_summary', 'key_findings', 'detailed_analysis',
            'confidence_score', 'market_impact_assessment'
        ]
        
        completed_fields = sum(1 for field in required_fields 
                             if field in analysis and analysis[field])
        
        return completed_fields / len(required_fields)