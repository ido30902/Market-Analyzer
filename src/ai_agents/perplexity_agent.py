"""
Perplexity AI agent for market research
"""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from loguru import logger

from .base_agent import BaseAIAgent
from ..config import config
from ..database.models import AgentType, ConfidenceLevel, RiskLevel


class PerplexityAgent(BaseAIAgent):
    """Base class for Perplexity-powered research agents"""
    
    def __init__(self, agent_type: AgentType, name: str):
        super().__init__(agent_type, name)
        self.api_url = "https://api.perplexity.ai/chat/completions"
        self.model = "llama-3.1-sonar-large-128k-online"
        self.max_tokens = 4000
    
    async def _execute_ai_request(
        self, 
        prompt: str, 
        model: Optional[str] = None,
        max_tokens: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Execute Perplexity AI API request"""
        
        if not config.api.perplexity_api_key:
            logger.error("Perplexity API key not configured")
            return None
        
        if model is None:
            model = self.model
        if max_tokens is None:
            max_tokens = self.max_tokens
        
        headers = {
            "Authorization": f"Bearer {config.api.perplexity_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a professional financial analyst conducting market research. Provide detailed, accurate, and well-structured analysis based on current data and reliable sources. Always cite your sources and include confidence assessments."
                },
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.1,  # Low temperature for more consistent analysis
            "top_p": 0.9,
            "search_domain_filter": ["perplexity.ai"],
            "return_images": False,
            "return_related_questions": False,
            "search_recency_filter": "day",  # Focus on recent information
            "top_k": 0,
            "stream": False,
            "presence_penalty": 0,
            "frequency_penalty": 0.1
        }
        
        try:
            async with self.session.post(self.api_url, headers=headers, json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    return result
                else:
                    error_text = await response.text()
                    logger.error(f"Perplexity API error {response.status}: {error_text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Perplexity API request failed: {e}")
            return None
    
    def parse_ai_response(self, response: Dict[str, Any]) -> Optional[str]:
        """Parse Perplexity API response"""
        try:
            if 'choices' in response and len(response['choices']) > 0:
                message = response['choices'][0].get('message', {})
                content = message.get('content', '')
                return content.strip()
            
            logger.error("Invalid Perplexity response structure")
            return None
            
        except Exception as e:
            logger.error(f"Failed to parse Perplexity response: {e}")
            return None


class StatisticalDataAgent(PerplexityAgent):
    """Agent for statistical market data analysis"""
    
    def __init__(self):
        super().__init__(AgentType.STATISTICAL_DATA, "Statistical Market Data Agent")
    
    async def conduct_research(self, market_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Conduct statistical market data analysis"""
        start_time = datetime.utcnow()
        
        try:
            # Create prompt
            prompt = self.create_prompt(market_data, **kwargs)
            
            # Make AI request
            response = await self.retry_ai_request(prompt)
            
            if not response:
                raise Exception("Failed to get AI response")
            
            # Parse response
            analysis_text = self.parse_ai_response(response)
            if not analysis_text:
                raise Exception("Failed to parse AI response")
            
            # Structure the analysis
            analysis = self._structure_analysis(analysis_text, market_data)
            analysis['processing_time_seconds'] = self.calculate_processing_time(start_time)
            analysis['raw_output'] = response
            
            return analysis
            
        except Exception as e:
            logger.error(f"Statistical data analysis failed: {e}")
            return self._create_fallback_analysis(market_data, start_time)
    
    def create_prompt(self, market_data: Dict[str, Any], **kwargs) -> str:
        """Create prompt for statistical market data analysis"""
        
        current_date = datetime.utcnow().strftime("%Y-%m-%d")
        formatted_data = self.format_market_data_for_prompt(market_data)
        
        prompt = f"""
Analyze the following statistical market data for {current_date}. Compare current values to:
- Previous day
- Previous week  
- Previous month
- Same period last year

Data: {formatted_data}

Provide a comprehensive analysis including:

1. KEY STATISTICAL CHANGES
   - Identify the most significant percentage variations
   - Note any values that moved more than 2% daily or 5% weekly
   - Highlight unusual or extreme movements

2. REGIONAL COMPARISONS (US vs EU vs China)
   - Compare performance across major regions
   - Identify divergences or convergences in trends
   - Note relative strength or weakness by region

3. TREND IDENTIFICATION
   - Classify current trends as bullish/bearish/neutral for each major category
   - Identify momentum changes from previous periods
   - Note any trend reversals or accelerations

4. STATISTICAL SIGNIFICANCE
   - Assess which changes are statistically meaningful vs normal volatility
   - Identify patterns that deviate from historical norms
   - Rate confidence in trend assessments

5. CORRELATION ANALYSIS
   - Note correlations between different asset classes
   - Identify unusual correlation breakdowns or strengthening
   - Analyze cross-regional correlations

Format your response as a structured analysis with clear sections. Include confidence scores (High/Medium/Low) for major assessments. Cite specific data points and calculations where relevant.

Focus on quantitative analysis and statistical interpretation rather than qualitative speculation.
"""
        
        return prompt.strip()
    
    def _structure_analysis(self, analysis_text: str, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Structure the analysis into required format"""
        
        # Extract sections from the analysis
        sections = self._extract_sections(analysis_text)
        
        return {
            'agent_type': self.agent_type,
            'executive_summary': sections.get('summary', analysis_text[:500] + '...' if len(analysis_text) > 500 else analysis_text),
            'key_findings': self.extract_key_findings(analysis_text),
            'detailed_analysis': analysis_text,
            'metrics_analyzed': list(market_data.keys()),
            'data_sources': ['yahoo_finance', 'fred_api'],
            'confidence_score': self.extract_confidence_level(analysis_text),
            'market_impact_assessment': self.extract_risk_level(analysis_text),
            'affected_sectors': self.extract_affected_sectors(analysis_text),
            'affected_regions': self.extract_affected_regions(analysis_text),
            'data_quality_score': self.calculate_data_quality_score(market_data),
            'completeness_score': 0.0  # Will be calculated after validation
        }
    
    def _extract_sections(self, text: str) -> Dict[str, str]:
        """Extract different sections from analysis text"""
        sections = {}
        lines = text.split('\n')
        current_section = 'summary'
        section_content = []
        
        for line in lines:
            line = line.strip()
            
            # Check for section headers
            if any(header in line.lower() for header in ['key statistical', 'regional comparison', 'trend identification']):
                if section_content:
                    sections[current_section] = '\n'.join(section_content)
                
                if 'statistical' in line.lower():
                    current_section = 'statistical_changes'
                elif 'regional' in line.lower():
                    current_section = 'regional_comparison'
                elif 'trend' in line.lower():
                    current_section = 'trend_analysis'
                else:
                    current_section = 'other'
                
                section_content = []
            else:
                section_content.append(line)
        
        # Add the last section
        if section_content:
            sections[current_section] = '\n'.join(section_content)
        
        return sections
    
    def _create_fallback_analysis(self, market_data: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Create fallback analysis when AI request fails"""
        return {
            'agent_type': self.agent_type,
            'executive_summary': 'Statistical analysis unavailable due to technical issues. Market data collection was successful.',
            'key_findings': ['AI analysis temporarily unavailable', 'Raw market data available for manual review'],
            'detailed_analysis': f'Statistical analysis could not be completed. {len(market_data)} data points were collected successfully.',
            'metrics_analyzed': list(market_data.keys()),
            'data_sources': ['yahoo_finance', 'fred_api'],
            'confidence_score': ConfidenceLevel.LOW,
            'market_impact_assessment': RiskLevel.MEDIUM,
            'affected_sectors': [],
            'affected_regions': [],
            'processing_time_seconds': self.calculate_processing_time(start_time),
            'data_quality_score': self.calculate_data_quality_score(market_data),
            'completeness_score': 0.3,
            'raw_output': {'error': 'AI analysis failed'}
        }


class PoliticalOverviewAgent(PerplexityAgent):
    """Agent for political overview analysis"""
    
    def __init__(self):
        super().__init__(AgentType.POLITICAL_OVERVIEW, "Political Overview Agent")
    
    async def conduct_research(self, market_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Conduct political overview analysis"""
        start_time = datetime.utcnow()
        
        try:
            prompt = self.create_prompt(market_data, **kwargs)
            response = await self.retry_ai_request(prompt)
            
            if not response:
                raise Exception("Failed to get AI response")
            
            analysis_text = self.parse_ai_response(response)
            if not analysis_text:
                raise Exception("Failed to parse AI response")
            
            analysis = self._structure_analysis(analysis_text, market_data)
            analysis['processing_time_seconds'] = self.calculate_processing_time(start_time)
            analysis['raw_output'] = response
            
            return analysis
            
        except Exception as e:
            logger.error(f"Political overview analysis failed: {e}")
            return self._create_fallback_analysis(market_data, start_time)
    
    def create_prompt(self, market_data: Dict[str, Any], **kwargs) -> str:
        """Create prompt for political overview analysis"""
        
        current_date = datetime.utcnow().strftime("%Y-%m-%d")
        
        prompt = f"""
Conduct political analysis for {current_date} focusing on market-relevant developments:

Research and analyze:

1. ACTIVE CONFLICTS affecting global trade/commodities
   - Wars, trade disputes, sanctions impacting markets
   - Supply chain disruptions due to geopolitical tensions
   - Energy and commodity flow disruptions
   - Economic impacts of ongoing conflicts

2. POLITICAL POLLS/ELECTIONS in US, EU, China with market implications
   - Upcoming elections and current polling data
   - Policy implications of potential electoral outcomes
   - Political stability indicators in major economies
   - Legislative developments affecting markets

3. NEW POLICIES or regulatory changes affecting markets
   - Central bank policy announcements
   - Trade policy changes and tariff adjustments
   - Financial regulation updates
   - Tax policy modifications

4. MAJOR DIPLOMATIC developments between economic powers
   - US-China relations and trade negotiations
   - US-EU diplomatic and economic coordination
   - EU-China relations and trade agreements
   - Other significant bilateral relationships

5. POLITICAL INSTABILITY indicators in key markets
   - Social unrest affecting economic activity
   - Government changes or political crises
   - Institutional stability concerns
   - Democratic backsliding or authoritarian trends

For each finding:
- Assess market impact potential (High/Medium/Low)
- Identify affected sectors/assets specifically
- Estimate timeline of impact (immediate/short-term/medium-term)
- Rate confidence in assessment (High/Medium/Low)

Output as structured analysis with sources cited. Focus on developments within the last 24-48 hours with particular attention to breaking news.

Prioritize events with direct market implications over general political news.
"""
        
        return prompt.strip()
    
    def _structure_analysis(self, analysis_text: str, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Structure political analysis"""
        return {
            'agent_type': self.agent_type,
            'executive_summary': analysis_text[:500] + '...' if len(analysis_text) > 500 else analysis_text,
            'key_findings': self.extract_key_findings(analysis_text, max_findings=7),
            'detailed_analysis': analysis_text,
            'metrics_analyzed': ['political_developments', 'policy_changes', 'geopolitical_events'],
            'data_sources': ['news_sources', 'government_websites', 'policy_databases'],
            'confidence_score': self.extract_confidence_level(analysis_text),
            'market_impact_assessment': self.extract_risk_level(analysis_text),
            'affected_sectors': self.extract_affected_sectors(analysis_text),
            'affected_regions': self.extract_affected_regions(analysis_text),
            'data_quality_score': 1.0,  # Political analysis doesn't depend on market data quality
            'completeness_score': 0.0
        }
    
    def _create_fallback_analysis(self, market_data: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Create fallback political analysis"""
        return {
            'agent_type': self.agent_type,
            'executive_summary': 'Political analysis unavailable due to technical issues. Manual review of current events recommended.',
            'key_findings': ['AI political analysis temporarily unavailable', 'Manual news review required'],
            'detailed_analysis': 'Political overview analysis could not be completed due to technical difficulties.',
            'metrics_analyzed': ['political_developments'],
            'data_sources': [],
            'confidence_score': ConfidenceLevel.LOW,
            'market_impact_assessment': RiskLevel.MEDIUM,
            'affected_sectors': [],
            'affected_regions': [],
            'processing_time_seconds': self.calculate_processing_time(start_time),
            'data_quality_score': 1.0,
            'completeness_score': 0.2,
            'raw_output': {'error': 'AI analysis failed'}
        }