"""
Commodities and raw materials analysis agent
"""

from datetime import datetime
from typing import Dict, List, Any
from loguru import logger

from .perplexity_agent import PerplexityAgent
from ..database.models import AgentType, ConfidenceLevel, RiskLevel


class CommoditiesAgent(PerplexityAgent):
    """Agent for commodities and raw materials analysis"""
    
    def __init__(self):
        super().__init__(AgentType.COMMODITIES, "Commodities & Raw Materials Agent")
    
    async def conduct_research(self, market_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Conduct commodities and raw materials analysis"""
        start_time = datetime.utcnow()
        
        try:
            # Filter market data for commodities
            commodity_data = self._filter_commodity_data(market_data)
            
            prompt = self.create_prompt(commodity_data, **kwargs)
            response = await self.retry_ai_request(prompt)
            
            if not response:
                raise Exception("Failed to get AI response")
            
            analysis_text = self.parse_ai_response(response)
            if not analysis_text:
                raise Exception("Failed to parse AI response")
            
            analysis = self._structure_analysis(analysis_text, commodity_data)
            analysis['processing_time_seconds'] = self.calculate_processing_time(start_time)
            analysis['raw_output'] = response
            
            return analysis
            
        except Exception as e:
            logger.error(f"Commodities analysis failed: {e}")
            return self._create_fallback_analysis(market_data, start_time)
    
    def _filter_commodity_data(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter market data for commodity-related symbols"""
        commodity_keywords = [
            'gold', 'silver', 'oil', 'copper', 'wheat', 'corn', 'coffee',
            'natural gas', 'brent', 'wti', 'gc=f', 'si=f', 'cl=f', 'bz=f',
            'ng=f', 'hg=f', 'zw=f', 'zc=f', 'kc=f'
        ]
        
        commodity_data = {}
        for symbol, data in market_data.items():
            if data is None:
                continue
            
            # Check if symbol or name contains commodity keywords
            symbol_lower = symbol.lower()
            name_lower = data.get('name', '').lower()
            data_type = data.get('data_type', '')
            
            if (any(keyword in symbol_lower for keyword in commodity_keywords) or
                any(keyword in name_lower for keyword in commodity_keywords) or
                data_type == 'commodity'):
                commodity_data[symbol] = data
        
        return commodity_data
    
    def create_prompt(self, commodity_data: Dict[str, Any], **kwargs) -> str:
        """Create prompt for commodities analysis"""
        
        current_date = datetime.utcnow().strftime("%Y-%m-%d")
        formatted_data = self.format_market_data_for_prompt(commodity_data)
        
        prompt = f"""
Analyze commodity and raw material price movements for {current_date}:

Commodity Data: {formatted_data}

Provide comprehensive analysis covering:

1. SIGNIFICANT PRICE CHANGES
   - Identify any commodities with >2% daily or >5% weekly moves
   - Rank commodities by volatility and price momentum
   - Compare current moves to historical volatility patterns
   - Note any unusual or extreme price movements

2. SUPPLY/DEMAND FACTORS affecting prices
   - Weather impacts on agricultural commodities
   - Production capacity changes in metals and energy
   - Inventory levels and storage capacity constraints
   - Transportation and logistics disruptions
   - Seasonal demand patterns and deviations

3. GEOPOLITICAL IMPACTS on commodity flows
   - War and conflict effects on production regions
   - Sanctions impacting commodity exports/imports
   - Trade route disruptions (shipping lanes, pipelines)
   - Political instability in major producing countries
   - Strategic reserve releases or stockpiling

4. CURRENCY EFFECTS on international pricing
   - USD strength/weakness impact on dollar-denominated commodities
   - Local currency effects in major producing regions
   - Purchasing power changes in major consuming countries
   - Hedging activity affecting price discovery

5. SUPPLY CHAIN AND INVENTORY ANALYSIS
   - Known inventory levels where data is available
   - Production capacity utilization rates
   - Import/export flow changes
   - Storage costs and availability
   - Forward curve implications

6. CROSS-COMMODITY CORRELATIONS
   - Energy complex inter-relationships
   - Agricultural commodity correlations
   - Metals pricing relationships
   - Commodity-equity sector correlations

For each major finding:
- Provide specific price levels and percentage changes
- Assess impact severity (High/Medium/Low)
- Estimate duration of impact (immediate/weeks/months)
- Rate confidence in analysis (High/Medium/Low)

Structure as detailed commodity report with risk assessments. Include forward-looking supply/demand indicators where available.

Focus on actionable intelligence for commodity-exposed sectors and trading implications.
"""
        
        return prompt.strip()
    
    def _structure_analysis(self, analysis_text: str, commodity_data: Dict[str, Any]) -> Dict[str, Any]:
        """Structure commodities analysis"""
        
        # Extract commodity-specific insights
        commodity_insights = self._extract_commodity_insights(analysis_text)
        
        return {
            'agent_type': self.agent_type,
            'executive_summary': analysis_text[:500] + '...' if len(analysis_text) > 500 else analysis_text,
            'key_findings': self.extract_key_findings(analysis_text, max_findings=8),
            'detailed_analysis': analysis_text,
            'metrics_analyzed': list(commodity_data.keys()) + ['supply_demand_factors', 'geopolitical_impacts'],
            'data_sources': ['yahoo_finance', 'commodity_exchanges', 'supply_data'],
            'confidence_score': self.extract_confidence_level(analysis_text),
            'market_impact_assessment': self.extract_risk_level(analysis_text),
            'affected_sectors': self._extract_commodity_sectors(analysis_text),
            'affected_regions': self.extract_affected_regions(analysis_text),
            'data_quality_score': self.calculate_data_quality_score(commodity_data),
            'completeness_score': 0.0,
            'commodity_insights': commodity_insights
        }
    
    def _extract_commodity_insights(self, analysis_text: str) -> Dict[str, Any]:
        """Extract commodity-specific insights from analysis"""
        insights = {
            'price_movers': [],
            'supply_disruptions': [],
            'demand_shifts': [],
            'geopolitical_risks': []
        }
        
        # Simple keyword-based extraction
        lines = analysis_text.split('\n')
        for line in lines:
            line_lower = line.lower()
            
            if any(word in line_lower for word in ['price', 'surge', 'drop', 'increase', 'decrease']):
                insights['price_movers'].append(line.strip())
            
            if any(word in line_lower for word in ['supply', 'production', 'shortage', 'disruption']):
                insights['supply_disruptions'].append(line.strip())
            
            if any(word in line_lower for word in ['demand', 'consumption', 'usage', 'requirement']):
                insights['demand_shifts'].append(line.strip())
            
            if any(word in line_lower for word in ['war', 'conflict', 'sanction', 'geopolitical']):
                insights['geopolitical_risks'].append(line.strip())
        
        # Limit to top 3 insights per category
        for category in insights:
            insights[category] = insights[category][:3]
        
        return insights
    
    def _extract_commodity_sectors(self, analysis_text: str) -> List[str]:
        """Extract commodity-related sectors from analysis"""
        commodity_sectors = [
            'Energy', 'Materials', 'Mining', 'Oil & Gas', 'Precious Metals',
            'Industrial Metals', 'Agriculture', 'Food & Beverage', 'Chemicals',
            'Steel', 'Aluminum', 'Copper', 'Transportation', 'Shipping',
            'Construction', 'Manufacturing'
        ]
        
        found_sectors = []
        text_lower = analysis_text.lower()
        
        for sector in commodity_sectors:
            if sector.lower() in text_lower:
                found_sectors.append(sector)
        
        return found_sectors
    
    def _create_fallback_analysis(self, market_data: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Create fallback commodities analysis"""
        commodity_data = self._filter_commodity_data(market_data)
        
        return {
            'agent_type': self.agent_type,
            'executive_summary': 'Commodities analysis unavailable due to technical issues. Raw commodity price data available.',
            'key_findings': [
                'AI commodities analysis temporarily unavailable',
                f'{len(commodity_data)} commodity data points collected',
                'Manual review of commodity prices recommended'
            ],
            'detailed_analysis': f'Commodities analysis could not be completed. {len(commodity_data)} commodity instruments were tracked.',
            'metrics_analyzed': list(commodity_data.keys()),
            'data_sources': ['yahoo_finance'],
            'confidence_score': ConfidenceLevel.LOW,
            'market_impact_assessment': RiskLevel.MEDIUM,
            'affected_sectors': ['Energy', 'Materials', 'Agriculture'],
            'affected_regions': [],
            'processing_time_seconds': self.calculate_processing_time(start_time),
            'data_quality_score': self.calculate_data_quality_score(commodity_data),
            'completeness_score': 0.2,
            'raw_output': {'error': 'AI analysis failed'},
            'commodity_insights': {
                'price_movers': [],
                'supply_disruptions': [],
                'demand_shifts': [],
                'geopolitical_risks': []
            }
        }