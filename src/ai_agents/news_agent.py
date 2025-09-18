"""
Financial and political news analysis agent
"""

from datetime import datetime
from typing import Dict, List, Any
from loguru import logger

from .perplexity_agent import PerplexityAgent
from ..database.models import AgentType, ConfidenceLevel, RiskLevel


class FinancialNewsAgent(PerplexityAgent):
    """Agent for financial and political news analysis"""
    
    def __init__(self):
        super().__init__(AgentType.FINANCIAL_NEWS, "Financial & Political News Agent")
    
    async def conduct_research(self, market_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Conduct financial and political news analysis"""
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
            logger.error(f"Financial news analysis failed: {e}")
            return self._create_fallback_analysis(market_data, start_time)
    
    def create_prompt(self, market_data: Dict[str, Any], **kwargs) -> str:
        """Create prompt for financial and political news analysis"""
        
        current_date = datetime.utcnow().strftime("%Y-%m-%d")
        
        prompt = f"""
Compile and analyze financial and political news for {current_date} with market relevance:

Focus areas:

1. CENTRAL BANK STATEMENTS/POLICY CHANGES (Fed, ECB, PBOC)
   - Interest rate decisions and forward guidance
   - Monetary policy stance changes
   - Quantitative easing or tightening measures
   - Central banker speeches and communications
   - Policy committee meeting minutes and implications

2. MAJOR CORPORATE ANNOUNCEMENTS affecting markets
   - Earnings releases and guidance updates
   - Merger and acquisition activity
   - Major corporate restructuring or strategy changes
   - CEO changes and leadership transitions
   - Significant contract wins or losses
   - Technology breakthroughs or setbacks

3. ECONOMIC DATA RELEASES and expert interpretations
   - GDP, inflation, employment data releases
   - Manufacturing and services PMI reports
   - Consumer confidence and spending data
   - Trade balance and international trade data
   - Housing market indicators
   - Business investment and capital expenditure data

4. TRADE/TARIFF DEVELOPMENTS between major economies
   - US-China trade negotiations and agreements
   - US-EU trade relations and disputes
   - WTO rulings and international trade law
   - Supply chain reshoring and nearshoring trends
   - Critical minerals and technology export controls

5. POLITICAL EVENTS with market implications
   - Election results and political transitions
   - Legislative developments affecting business
   - Regulatory changes in financial services
   - Infrastructure and spending bill progress
   - International diplomatic developments

6. REGULATORY CHANGES in financial sectors
   - Banking regulation updates
   - Securities law modifications
   - Cryptocurrency and digital asset regulations
   - ESG and climate-related financial disclosures
   - Antitrust and competition policy changes

For each news item:
- Summarize key points concisely (2-3 sentences)
- Assess market impact potential (Critical/High/Medium/Low)
- Indicate expected direction of impact (positive/negative/neutral)
- Identify affected asset classes and specific sectors
- Note immediate market reaction if available
- Rate news importance and confidence in assessment

Prioritize breaking news and developments with immediate market relevance from the last 24-48 hours.

Structure response as categorized news analysis with clear impact assessments.

Focus on actionable market intelligence rather than general news commentary.
"""
        
        return prompt.strip()
    
    def _structure_analysis(self, analysis_text: str, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Structure financial news analysis"""
        
        # Extract news categories and impact assessments
        news_insights = self._extract_news_insights(analysis_text)
        
        return {
            'agent_type': self.agent_type,
            'executive_summary': analysis_text[:500] + '...' if len(analysis_text) > 500 else analysis_text,
            'key_findings': self.extract_key_findings(analysis_text, max_findings=10),
            'detailed_analysis': analysis_text,
            'metrics_analyzed': ['news_sentiment', 'policy_changes', 'corporate_events', 'economic_data'],
            'data_sources': ['financial_news', 'central_banks', 'government_sources', 'corporate_filings'],
            'confidence_score': self.extract_confidence_level(analysis_text),
            'market_impact_assessment': self.extract_risk_level(analysis_text),
            'affected_sectors': self._extract_financial_sectors(analysis_text),
            'affected_regions': self.extract_affected_regions(analysis_text),
            'data_quality_score': 1.0,  # News analysis doesn't depend on market data quality
            'completeness_score': 0.0,
            'news_insights': news_insights
        }
    
    def _extract_news_insights(self, analysis_text: str) -> Dict[str, Any]:
        """Extract news-specific insights from analysis"""
        insights = {
            'central_bank_news': [],
            'corporate_news': [],
            'economic_data': [],
            'policy_changes': [],
            'market_moving_events': []
        }
        
        # Simple keyword-based extraction
        lines = analysis_text.split('\n')
        for line in lines:
            line_lower = line.lower()
            line_clean = line.strip()
            
            if not line_clean or len(line_clean) < 20:
                continue
            
            if any(word in line_lower for word in ['fed', 'ecb', 'pboc', 'central bank', 'interest rate', 'monetary']):
                insights['central_bank_news'].append(line_clean)
            
            elif any(word in line_lower for word in ['earnings', 'merger', 'acquisition', 'ceo', 'corporate']):
                insights['corporate_news'].append(line_clean)
            
            elif any(word in line_lower for word in ['gdp', 'inflation', 'employment', 'pmi', 'economic data']):
                insights['economic_data'].append(line_clean)
            
            elif any(word in line_lower for word in ['policy', 'regulation', 'law', 'regulatory', 'legislation']):
                insights['policy_changes'].append(line_clean)
            
            elif any(word in line_lower for word in ['market', 'trading', 'volatility', 'price', 'index']):
                insights['market_moving_events'].append(line_clean)
        
        # Limit to top 5 insights per category
        for category in insights:
            insights[category] = insights[category][:5]
        
        return insights
    
    def _extract_financial_sectors(self, analysis_text: str) -> List[str]:
        """Extract financial and market sectors from analysis"""
        financial_sectors = [
            'Banking', 'Insurance', 'Asset Management', 'Investment Banking',
            'Financial Services', 'Real Estate', 'REITs', 'Fintech',
            'Technology', 'Healthcare', 'Energy', 'Utilities', 'Consumer Goods',
            'Industrial', 'Materials', 'Telecommunications', 'Transportation',
            'Retail', 'Media', 'Aerospace & Defense', 'Automotive',
            'Pharmaceuticals', 'Biotechnology', 'Semiconductors'
        ]
        
        found_sectors = []
        text_lower = analysis_text.lower()
        
        for sector in financial_sectors:
            if sector.lower() in text_lower:
                found_sectors.append(sector)
        
        # Also look for specific sector mentions
        sector_keywords = {
            'Banking': ['bank', 'banks', 'lending', 'credit'],
            'Technology': ['tech', 'software', 'digital', 'ai', 'artificial intelligence'],
            'Energy': ['oil', 'gas', 'renewable', 'energy'],
            'Healthcare': ['health', 'medical', 'pharma', 'drug'],
            'Financial Services': ['finance', 'financial', 'investment', 'trading']
        }
        
        for sector, keywords in sector_keywords.items():
            if sector not in found_sectors:
                if any(keyword in text_lower for keyword in keywords):
                    found_sectors.append(sector)
        
        return list(set(found_sectors))  # Remove duplicates
    
    def _create_fallback_analysis(self, market_data: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Create fallback financial news analysis"""
        return {
            'agent_type': self.agent_type,
            'executive_summary': 'Financial news analysis unavailable due to technical issues. Manual news review recommended.',
            'key_findings': [
                'AI financial news analysis temporarily unavailable',
                'Recommend manual review of major financial news sources',
                'Check central bank communications and economic data releases'
            ],
            'detailed_analysis': 'Financial and political news analysis could not be completed due to technical difficulties. Manual review of current market-relevant news is recommended.',
            'metrics_analyzed': ['news_sentiment'],
            'data_sources': [],
            'confidence_score': ConfidenceLevel.LOW,
            'market_impact_assessment': RiskLevel.MEDIUM,
            'affected_sectors': [],
            'affected_regions': [],
            'processing_time_seconds': self.calculate_processing_time(start_time),
            'data_quality_score': 1.0,
            'completeness_score': 0.2,
            'raw_output': {'error': 'AI analysis failed'},
            'news_insights': {
                'central_bank_news': [],
                'corporate_news': [],
                'economic_data': [],
                'policy_changes': [],
                'market_moving_events': []
            }
        }