"""
Claude AI agent for final market analysis
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from loguru import logger
import anthropic

from .base_agent import BaseAIAgent
from ..config import config
from ..database.models import (
    AgentType, ConfidenceLevel, RiskLevel, MarketSentiment, 
    TrendDirection, PredictionScenario, ResearchReport, FinalAnalysis
)


class ClaudeAnalysisAgent(BaseAIAgent):
    """Claude-powered final analysis agent"""
    
    def __init__(self):
        super().__init__(AgentType.FINAL_ANALYSIS, "Final Analysis Agent")
        
        if not config.api.anthropic_api_key:
            logger.warning("Anthropic API key not configured - Claude analysis will be disabled")
            self.client = None
        else:
            self.client = anthropic.Anthropic(api_key=config.api.anthropic_api_key)
        
        self.model = "claude-3-5-sonnet-20241022"
        self.max_tokens = 8000
    
    async def _execute_ai_request(
        self, 
        prompt: str, 
        model: Optional[str] = None,
        max_tokens: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Execute Claude AI API request"""
        
        if not self.client:
            logger.error("Claude client not initialized")
            return None
        
        if model is None:
            model = self.model
        if max_tokens is None:
            max_tokens = self.max_tokens
        
        try:
            message = self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=0.1,  # Low temperature for consistent analysis
                system="You are a senior market analyst with decades of experience creating comprehensive daily market reports. You synthesize information from multiple sources to provide actionable investment intelligence. Your analyses are thorough, objective, and include appropriate confidence assessments and risk warnings.",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            return {
                "content": message.content[0].text,
                "usage": {
                    "input_tokens": message.usage.input_tokens,
                    "output_tokens": message.usage.output_tokens
                }
            }
            
        except Exception as e:
            logger.error(f"Claude API request failed: {e}")
            return None
    
    async def conduct_comprehensive_analysis(
        self, 
        research_reports: List[ResearchReport],
        historical_analyses: List[FinalAnalysis],
        market_data: Dict[str, Any],
        **kwargs
    ) -> Dict[str, Any]:
        """Conduct comprehensive final analysis"""
        start_time = datetime.utcnow()
        
        try:
            # Create comprehensive prompt
            prompt = self.create_comprehensive_prompt(
                research_reports, 
                historical_analyses, 
                market_data
            )
            
            # Make AI request
            response = await self.retry_ai_request(prompt)
            
            if not response:
                raise Exception("Failed to get Claude response")
            
            # Parse and structure response
            analysis = self._parse_comprehensive_response(response["content"])
            analysis['processing_time_seconds'] = self.calculate_processing_time(start_time)
            analysis['raw_output'] = response
            
            # Add source report references
            analysis['source_report_ids'] = [report.id for report in research_reports if report.id]
            analysis['data_sources_count'] = len(set(
                source for report in research_reports 
                for source in report.data_sources
            ))
            
            return analysis
            
        except Exception as e:
            logger.error(f"Comprehensive analysis failed: {e}")
            return self._create_fallback_analysis(research_reports, start_time)
    
    def create_comprehensive_prompt(
        self,
        research_reports: List[ResearchReport],
        historical_analyses: List[FinalAnalysis],
        market_data: Dict[str, Any]
    ) -> str:
        """Create comprehensive analysis prompt for Claude"""
        
        current_date = datetime.utcnow().strftime("%Y-%m-%d")
        
        # Format research reports
        formatted_reports = self._format_research_reports(research_reports)
        
        # Format historical context
        historical_context = self._format_historical_context(historical_analyses)
        
        # Format key market data
        key_metrics = self._format_key_metrics(market_data)
        
        prompt = f"""
You are creating a comprehensive daily market analysis report for {current_date}. You have received research from four specialized agents covering different aspects of the market:

RESEARCH INPUTS:
{formatted_reports}

HISTORICAL CONTEXT (Last 7 Days):
{historical_context}

KEY MARKET METRICS:
{key_metrics}

Create a comprehensive analysis with the following structure:

## EXECUTIVE SUMMARY (2-3 paragraphs)
- Most significant market developments of the day
- Overall market sentiment assessment (Very Bullish/Bullish/Neutral/Bearish/Very Bearish)
- Key risk factors identified across all research areas

## TREND ANALYSIS
### Short-term trends (1-4 weeks outlook)
- Direction: Strong Up/Up/Sideways/Down/Strong Down
- Key drivers and momentum factors
- Expected volatility levels

### Medium-term trends (1-6 months outlook)
- Direction and underlying fundamentals
- Structural changes affecting markets
- Policy impacts and timing

### Long-term considerations (6+ months to 2 years)
- Secular trends and structural shifts
- Demographic and technological factors
- Comparison to historical patterns and cycles

## REGIONAL ANALYSIS
### US Market Conditions and Outlook
- Economic indicators and policy impacts
- Sector leadership and rotation patterns
- Key risks and opportunities

### European Market Conditions and Outlook
- Economic integration and policy coordination
- Brexit and geopolitical considerations
- ECB policy and inflation dynamics

### Chinese Market Conditions and Outlook
- Growth trajectory and policy support
- Trade relationships and supply chains
- Regulatory environment and market access

### Cross-regional Correlations and Divergences
- Synchronized vs divergent trends
- Capital flow patterns
- Currency and trade relationships

## RISK ASSESSMENT
Rate each category as Critical/High/Medium/Low/Minimal:

### Market Volatility Risks
- Technical and fundamental volatility drivers
- Liquidity conditions and market structure

### Geopolitical Risks
- Conflict and tension impacts
- Trade and diplomatic relationships

### Inflation/Deflation Risks
- Price pressure trajectories
- Central bank response capabilities

### Currency Risks
- Exchange rate volatility and trends
- Carry trade and capital flow risks

### Systemic Risks
- Financial system stability
- Interconnectedness and contagion potential

## PREDICTIVE INSIGHTS
### Probability-weighted scenarios for major indices
Create 2-3 scenarios with probabilities, key assumptions, and potential catalysts

### Commodity Price Projections
- Energy, metals, and agricultural outlook
- Supply/demand balance shifts

### Currency Movement Expectations
- Major pair directions and ranges
- Central bank policy divergence impacts

### Interest Rate Trajectory Estimates
- Fed, ECB, and other major central bank paths
- Yield curve implications

### Confidence Intervals
- Rate overall confidence as Very High/High/Medium/Low/Very Low
- Specify uncertainty ranges where appropriate

## ACTIONABLE INTELLIGENCE
### Sectors to Watch Closely
- Specific industries with elevated opportunity/risk
- Rotation and leadership change indicators

### Potential Market Catalysts in Coming Weeks
- Scheduled events and data releases
- Unscheduled risk factors to monitor

### Risk Mitigation Considerations
- Portfolio positioning recommendations
- Hedging strategies and considerations

### Opportunities Identified
- Emerging themes and investment prospects
- Timing considerations and entry points

Maintain objectivity throughout, cite confidence levels for major assessments, and acknowledge uncertainties. Use clear, professional language suitable for institutional investors and financial professionals.

Focus on synthesizing the research rather than repeating it. Identify patterns, contradictions, and implications across the different research areas.
"""
        
        return prompt.strip()
    
    def _format_research_reports(self, reports: List[ResearchReport]) -> str:
        """Format research reports for prompt inclusion"""
        if not reports:
            return "No research reports available."
        
        formatted_sections = []
        
        for report in reports:
            agent_name = report.agent_type.value.replace('_', ' ').title()
            
            section = f"""
### {agent_name} Analysis
**Confidence:** {report.confidence_score.value}
**Market Impact:** {report.market_impact_assessment.value}

**Executive Summary:**
{report.executive_summary}

**Key Findings:**
{chr(10).join(f"• {finding}" for finding in report.key_findings)}

**Affected Sectors:** {", ".join(report.affected_sectors) if report.affected_sectors else "None specified"}
**Affected Regions:** {", ".join([r.value for r in report.affected_regions]) if report.affected_regions else "Global"}
"""
            formatted_sections.append(section)
        
        return "\n".join(formatted_sections)
    
    def _format_historical_context(self, historical_analyses: List[FinalAnalysis]) -> str:
        """Format historical analyses for context"""
        if not historical_analyses:
            return "No historical context available."
        
        # Sort by date (most recent first)
        sorted_analyses = sorted(historical_analyses, key=lambda x: x.date, reverse=True)
        
        context_items = []
        for i, analysis in enumerate(sorted_analyses[:7]):  # Last 7 days
            days_ago = i + 1
            date_str = analysis.date.strftime("%Y-%m-%d")
            
            context_item = f"""
**{days_ago} day(s) ago ({date_str}):**
- Sentiment: {analysis.overall_sentiment.value}
- Trends: ST={analysis.short_term_trend.value}, MT={analysis.medium_term_trend.value}, LT={analysis.long_term_trend.value}
- Key developments: {"; ".join(analysis.key_developments[:3])}
"""
            context_items.append(context_item)
        
        return "\n".join(context_items)
    
    def _format_key_metrics(self, market_data: Dict[str, Any]) -> str:
        """Format key market metrics for prompt"""
        if not market_data:
            return "No market data available."
        
        # Group by categories
        indices = []
        currencies = []
        commodities = []
        rates = []
        
        for symbol, data in market_data.items():
            if data is None:
                continue
            
            data_type = data.get('data_type', '')
            name = data.get('name', symbol)
            current = data.get('current_value', 0)
            daily_change = data.get('daily_change_percent', 0)
            
            formatted_line = f"  {name}: {current:.2f} ({daily_change:+.2f}%)"
            
            if data_type == 'stock_index':
                indices.append(formatted_line)
            elif data_type == 'currency':
                currencies.append(formatted_line)
            elif data_type == 'commodity':
                commodities.append(formatted_line)
            elif data_type == 'interest_rate':
                rates.append(formatted_line)
        
        sections = []
        if indices:
            sections.append("**Stock Indices:**\n" + "\n".join(indices[:5]))
        if currencies:
            sections.append("**Currencies:**\n" + "\n".join(currencies[:5]))
        if commodities:
            sections.append("**Commodities:**\n" + "\n".join(commodities[:5]))
        if rates:
            sections.append("**Interest Rates:**\n" + "\n".join(rates[:5]))
        
        return "\n\n".join(sections)
    
    def _parse_comprehensive_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Claude's comprehensive response into structured format"""
        
        sections = self._extract_response_sections(response_text)
        
        return {
            'agent_type': self.agent_type,
            'executive_summary': sections.get('executive_summary', response_text[:500]),
            'overall_sentiment': self._extract_sentiment(sections.get('executive_summary', '')),
            'key_developments': self._extract_key_developments(sections.get('executive_summary', '')),
            
            # Trend analysis
            'short_term_trend': self._extract_trend_direction(sections.get('trend_analysis', ''), 'short'),
            'medium_term_trend': self._extract_trend_direction(sections.get('trend_analysis', ''), 'medium'),
            'long_term_trend': self._extract_trend_direction(sections.get('trend_analysis', ''), 'long'),
            'trend_confidence': self.extract_confidence_level(sections.get('trend_analysis', '')),
            
            # Regional analysis
            'us_outlook': sections.get('us_outlook', 'Analysis not available'),
            'eu_outlook': sections.get('eu_outlook', 'Analysis not available'),
            'china_outlook': sections.get('china_outlook', 'Analysis not available'),
            'regional_correlations': sections.get('regional_correlations', 'Analysis not available'),
            
            # Risk assessments
            'market_volatility_risk': self._extract_specific_risk(sections.get('risk_assessment', ''), 'volatility'),
            'geopolitical_risk': self._extract_specific_risk(sections.get('risk_assessment', ''), 'geopolitical'),
            'inflation_risk': self._extract_specific_risk(sections.get('risk_assessment', ''), 'inflation'),
            'currency_risk': self._extract_specific_risk(sections.get('risk_assessment', ''), 'currency'),
            'systemic_risk': self._extract_specific_risk(sections.get('risk_assessment', ''), 'systemic'),
            
            # Predictions and recommendations
            'prediction_scenarios': self._extract_prediction_scenarios(sections.get('predictive_insights', '')),
            'sectors_to_watch': self._extract_sectors_to_watch(sections.get('actionable_intelligence', '')),
            'potential_catalysts': self._extract_catalysts(sections.get('actionable_intelligence', '')),
            'recommendations': self._extract_recommendations(sections.get('actionable_intelligence', '')),
            'opportunities': self._extract_opportunities(sections.get('actionable_intelligence', '')),
            'risk_mitigation': self._extract_risk_mitigation(sections.get('actionable_intelligence', '')),
            
            # Analysis metadata
            'overall_confidence': self.extract_confidence_level(response_text),
            'total_processing_time_seconds': 0.0,  # Will be set by caller
            'data_sources_count': 0,  # Will be set by caller
            
            # Historical comparisons (simplified for this implementation)
            'comparison_to_previous_day': 'Analysis comparison not implemented',
            'comparison_to_previous_week': 'Analysis comparison not implemented',
            'historical_pattern_notes': 'Pattern analysis not implemented'
        }
    
    def _extract_response_sections(self, response_text: str) -> Dict[str, str]:
        """Extract different sections from Claude's response"""
        sections = {}
        current_section = 'general'
        section_content = []
        
        lines = response_text.split('\n')
        
        for line in lines:
            line_stripped = line.strip()
            
            # Check for section headers
            if line_stripped.startswith('#') or line_stripped.startswith('**'):
                # Save previous section
                if section_content:
                    sections[current_section] = '\n'.join(section_content)
                
                # Determine new section
                line_lower = line_stripped.lower()
                if 'executive summary' in line_lower:
                    current_section = 'executive_summary'
                elif 'trend analysis' in line_lower:
                    current_section = 'trend_analysis'
                elif 'us market' in line_lower:
                    current_section = 'us_outlook'
                elif 'european market' in line_lower:
                    current_section = 'eu_outlook'
                elif 'chinese market' in line_lower:
                    current_section = 'china_outlook'
                elif 'cross-regional' in line_lower:
                    current_section = 'regional_correlations'
                elif 'risk assessment' in line_lower:
                    current_section = 'risk_assessment'
                elif 'predictive insights' in line_lower:
                    current_section = 'predictive_insights'
                elif 'actionable intelligence' in line_lower:
                    current_section = 'actionable_intelligence'
                else:
                    current_section = 'other'
                
                section_content = []
            else:
                section_content.append(line)
        
        # Add the last section
        if section_content:
            sections[current_section] = '\n'.join(section_content)
        
        return sections
    
    def _extract_sentiment(self, text: str) -> MarketSentiment:
        """Extract overall market sentiment"""
        text_lower = text.lower()
        
        if any(phrase in text_lower for phrase in ['very bullish', 'extremely positive', 'very optimistic']):
            return MarketSentiment.VERY_BULLISH
        elif any(phrase in text_lower for phrase in ['bullish', 'positive', 'optimistic']):
            return MarketSentiment.BULLISH
        elif any(phrase in text_lower for phrase in ['very bearish', 'extremely negative', 'very pessimistic']):
            return MarketSentiment.VERY_BEARISH
        elif any(phrase in text_lower for phrase in ['bearish', 'negative', 'pessimistic']):
            return MarketSentiment.BEARISH
        else:
            return MarketSentiment.NEUTRAL
    
    def _extract_trend_direction(self, text: str, timeframe: str) -> TrendDirection:
        """Extract trend direction for specific timeframe"""
        text_lower = text.lower()
        timeframe_section = ""
        
        # Find the relevant timeframe section
        if timeframe == 'short':
            keywords = ['short-term', 'short term', '1-4 weeks']
        elif timeframe == 'medium':
            keywords = ['medium-term', 'medium term', '1-6 months']
        else:  # long
            keywords = ['long-term', 'long term', '6+ months', '6 months']
        
        lines = text.split('\n')
        in_section = False
        section_lines = []
        
        for line in lines:
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in keywords):
                in_section = True
                continue
            elif in_section and (line.startswith('#') or line.startswith('**')):
                break
            elif in_section:
                section_lines.append(line)
        
        timeframe_section = ' '.join(section_lines).lower()
        
        if any(phrase in timeframe_section for phrase in ['strong up', 'strongly upward', 'very bullish']):
            return TrendDirection.STRONG_UP
        elif any(phrase in timeframe_section for phrase in ['up', 'upward', 'rising', 'bullish']):
            return TrendDirection.UP
        elif any(phrase in timeframe_section for phrase in ['strong down', 'strongly downward', 'very bearish']):
            return TrendDirection.STRONG_DOWN
        elif any(phrase in timeframe_section for phrase in ['down', 'downward', 'falling', 'bearish']):
            return TrendDirection.DOWN
        else:
            return TrendDirection.SIDEWAYS
    
    def _extract_specific_risk(self, text: str, risk_type: str) -> RiskLevel:
        """Extract specific risk level from risk assessment text"""
        text_lower = text.lower()
        
        # Find the relevant risk section
        risk_keywords = {
            'volatility': ['volatility', 'vol'],
            'geopolitical': ['geopolitical', 'geopolitics', 'political'],
            'inflation': ['inflation', 'deflation'],
            'currency': ['currency', 'forex', 'exchange rate'],
            'systemic': ['systemic', 'system']
        }
        
        keywords = risk_keywords.get(risk_type, [risk_type])
        
        # Look for the risk level near these keywords
        lines = text.split('\n')
        for line in lines:
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in keywords):
                if 'critical' in line_lower:
                    return RiskLevel.CRITICAL
                elif 'high' in line_lower:
                    return RiskLevel.HIGH
                elif 'medium' in line_lower:
                    return RiskLevel.MEDIUM
                elif 'low' in line_lower:
                    return RiskLevel.LOW
                elif 'minimal' in line_lower:
                    return RiskLevel.MINIMAL
        
        return RiskLevel.MEDIUM  # Default
    
    def _extract_prediction_scenarios(self, text: str) -> List[PredictionScenario]:
        """Extract prediction scenarios from text"""
        scenarios = []
        
        # Simple extraction - look for scenario patterns
        lines = text.split('\n')
        current_scenario = None
        
        for line in lines:
            line_stripped = line.strip()
            
            # Look for scenario indicators
            if any(word in line_stripped.lower() for word in ['scenario', 'probability', '%']):
                if current_scenario:
                    scenarios.append(current_scenario)
                
                # Extract probability if present
                probability = 0.33  # Default
                if '%' in line_stripped:
                    try:
                        prob_str = line_stripped.split('%')[0]
                        prob_match = [char for char in prob_str if char.isdigit() or char == '.']
                        if prob_match:
                            probability = float(''.join(prob_match)) / 100
                    except:
                        pass
                
                current_scenario = PredictionScenario(
                    scenario_name=line_stripped[:50],
                    probability=min(max(probability, 0.0), 1.0),
                    description=line_stripped,
                    key_assumptions=[],
                    potential_catalysts=[],
                    risk_factors=[]
                )
            elif current_scenario and line_stripped:
                # Add to description
                current_scenario.description += " " + line_stripped
        
        if current_scenario:
            scenarios.append(current_scenario)
        
        return scenarios[:3]  # Limit to 3 scenarios
    
    def _extract_sectors_to_watch(self, text: str) -> List[str]:
        """Extract sectors to watch from actionable intelligence"""
        sectors = []
        lines = text.split('\n')
        
        for line in lines:
            if 'sector' in line.lower() and ('watch' in line.lower() or 'monitor' in line.lower()):
                # Extract sector names
                sector_names = self.extract_affected_sectors(line)
                sectors.extend(sector_names)
        
        return list(set(sectors))[:10]  # Unique sectors, limit to 10
    
    def _extract_catalysts(self, text: str) -> List[str]:
        """Extract potential market catalysts"""
        catalysts = []
        lines = text.split('\n')
        
        for line in lines:
            line_lower = line.lower()
            if any(word in line_lower for word in ['catalyst', 'event', 'release', 'announcement']):
                if len(line.strip()) > 10:
                    catalysts.append(line.strip())
        
        return catalysts[:8]  # Limit to 8 catalysts
    
    def _extract_recommendations(self, text: str) -> List[str]:
        """Extract recommendations from actionable intelligence"""
        recommendations = []
        lines = text.split('\n')
        
        for line in lines:
            line_stripped = line.strip()
            if (line_stripped.startswith('•') or line_stripped.startswith('-') or
                'recommend' in line_stripped.lower() or 'suggest' in line_stripped.lower()):
                if len(line_stripped) > 10:
                    recommendations.append(line_stripped.lstrip('•-* '))
        
        return recommendations[:6]  # Limit to 6 recommendations
    
    def _extract_opportunities(self, text: str) -> List[str]:
        """Extract identified opportunities"""
        opportunities = []
        lines = text.split('\n')
        
        for line in lines:
            if 'opportunit' in line.lower() and len(line.strip()) > 10:
                opportunities.append(line.strip())
        
        return opportunities[:5]  # Limit to 5 opportunities
    
    def _extract_risk_mitigation(self, text: str) -> List[str]:
        """Extract risk mitigation strategies"""
        mitigations = []
        lines = text.split('\n')
        
        for line in lines:
            line_lower = line.lower()
            if any(word in line_lower for word in ['mitigation', 'hedge', 'protect', 'diversif']):
                if len(line.strip()) > 10:
                    mitigations.append(line.strip())
        
        return mitigations[:5]  # Limit to 5 mitigations
    
    def _extract_key_developments(self, text: str) -> List[str]:
        """Extract key developments from executive summary"""
        developments = []
        
        # Look for sentences that seem important
        sentences = text.replace('\n', ' ').split('.')
        
        for sentence in sentences:
            sentence = sentence.strip()
            if (len(sentence) > 20 and 
                any(word in sentence.lower() for word in ['significant', 'major', 'key', 'important', 'notable'])):
                developments.append(sentence)
        
        return developments[:5]  # Limit to 5 key developments
    
    def _create_fallback_analysis(self, research_reports: List[ResearchReport], start_time: datetime) -> Dict[str, Any]:
        """Create fallback analysis when Claude is unavailable"""
        
        # Aggregate basic info from research reports
        available_agents = [report.agent_type.value for report in research_reports]
        key_findings = []
        for report in research_reports:
            key_findings.extend(report.key_findings[:2])  # Top 2 from each
        
        return {
            'agent_type': self.agent_type,
            'executive_summary': f'Comprehensive analysis unavailable due to technical issues. Research available from {len(research_reports)} agents: {", ".join(available_agents)}.',
            'overall_sentiment': MarketSentiment.NEUTRAL,
            'key_developments': key_findings[:5],
            'short_term_trend': TrendDirection.SIDEWAYS,
            'medium_term_trend': TrendDirection.SIDEWAYS,
            'long_term_trend': TrendDirection.SIDEWAYS,
            'trend_confidence': ConfidenceLevel.LOW,
            'us_outlook': 'Analysis unavailable',
            'eu_outlook': 'Analysis unavailable',
            'china_outlook': 'Analysis unavailable',
            'regional_correlations': 'Analysis unavailable',
            'market_volatility_risk': RiskLevel.MEDIUM,
            'geopolitical_risk': RiskLevel.MEDIUM,
            'inflation_risk': RiskLevel.MEDIUM,
            'currency_risk': RiskLevel.MEDIUM,
            'systemic_risk': RiskLevel.MEDIUM,
            'prediction_scenarios': [],
            'sectors_to_watch': [],
            'potential_catalysts': [],
            'recommendations': ['Manual review of individual research reports recommended'],
            'opportunities': [],
            'risk_mitigation': ['Maintain diversified positioning due to analysis limitations'],
            'processing_time_seconds': self.calculate_processing_time(start_time),
            'overall_confidence': ConfidenceLevel.LOW,
            'total_processing_time_seconds': 0.0,
            'data_sources_count': 0,
            'source_report_ids': [report.id for report in research_reports if report.id],
            'comparison_to_previous_day': 'Analysis unavailable',
            'comparison_to_previous_week': 'Analysis unavailable',
            'historical_pattern_notes': 'Analysis unavailable',
            'raw_output': {'error': 'Claude analysis failed'}
        }