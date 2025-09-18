"""
HTML email report generator
"""

import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from jinja2 import Template
from loguru import logger
import premailer

from ..database.models import FinalAnalysis, RiskLevel, MarketSentiment, TrendDirection


class HTMLReportGenerator:
    """Generates HTML email reports from analysis data"""
    
    def __init__(self):
        self.template = self._create_html_template()
    
    def generate_report(
        self, 
        analysis: FinalAnalysis,
        market_data: Optional[Dict[str, Any]] = None,
        include_raw_data: bool = False
    ) -> Dict[str, Any]:
        """Generate HTML email report from analysis"""
        
        try:
            # Prepare template data
            template_data = self._prepare_template_data(analysis, market_data)
            
            # Render HTML
            html_content = self.template.render(**template_data)
            
            # Inline CSS for better email compatibility
            inlined_html = premailer.transform(html_content)
            
            # Generate metadata
            metadata = self._generate_metadata(analysis, inlined_html)
            
            return {
                'html_content': inlined_html,
                'subject': self._generate_subject(analysis),
                'metadata': metadata,
                'size_bytes': len(inlined_html.encode('utf-8')),
                'report_id': str(uuid.uuid4())
            }
            
        except Exception as e:
            logger.error(f"Failed to generate HTML report: {e}")
            return self._generate_fallback_report(analysis)
    
    def _prepare_template_data(
        self, 
        analysis: FinalAnalysis,
        market_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Prepare data for template rendering"""
        
        # Format date
        report_date = analysis.date.strftime("%B %d, %Y")
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        # Next report date (tomorrow at 10 AM UTC+1)
        next_date = (analysis.date + timedelta(days=1)).strftime("%B %d, %Y")
        
        # Sentiment styling
        sentiment_class, sentiment_color = self._get_sentiment_styling(analysis.overall_sentiment)
        
        # Risk level styling
        risk_levels = {
            'market_volatility': self._format_risk_level(analysis.market_volatility_risk),
            'geopolitical': self._format_risk_level(analysis.geopolitical_risk),
            'inflation': self._format_risk_level(analysis.inflation_risk),
            'currency': self._format_risk_level(analysis.currency_risk),
            'systemic': self._format_risk_level(analysis.systemic_risk)
        }
        
        # Trend arrows and colors
        trends = {
            'short_term': self._format_trend(analysis.short_term_trend),
            'medium_term': self._format_trend(analysis.medium_term_trend),
            'long_term': self._format_trend(analysis.long_term_trend)
        }
        
        # Key market data summary
        market_summary = self._format_market_summary(market_data) if market_data else None
        
        return {
            'report_date': report_date,
            'timestamp': timestamp,
            'next_date': next_date,
            'report_id': str(uuid.uuid4())[:8],
            
            # Analysis content
            'analysis': analysis,
            'executive_summary': self._format_paragraphs(analysis.executive_summary),
            'sentiment': analysis.overall_sentiment.value.replace('_', ' ').title(),
            'sentiment_class': sentiment_class,
            'sentiment_color': sentiment_color,
            
            # Trends
            'trends': trends,
            'trend_confidence': analysis.trend_confidence.value.replace('_', ' ').title(),
            
            # Regional analysis
            'us_outlook': self._format_paragraphs(analysis.us_outlook),
            'eu_outlook': self._format_paragraphs(analysis.eu_outlook),
            'china_outlook': self._format_paragraphs(analysis.china_outlook),
            'regional_correlations': self._format_paragraphs(analysis.regional_correlations),
            
            # Risk assessment
            'risk_levels': risk_levels,
            
            # Predictions and recommendations
            'prediction_scenarios': analysis.prediction_scenarios,
            'sectors_to_watch': analysis.sectors_to_watch,
            'potential_catalysts': analysis.potential_catalysts,
            'recommendations': analysis.recommendations,
            'opportunities': analysis.opportunities,
            'risk_mitigation': analysis.risk_mitigation,
            
            # Metadata
            'confidence': analysis.overall_confidence.value.replace('_', ' ').title(),
            'processing_time': f"{analysis.total_processing_time_seconds:.1f}",
            'data_sources': analysis.data_sources_count,
            
            # Market data
            'market_summary': market_summary,
            
            # Key developments
            'key_developments': analysis.key_developments,
        }
    
    def _get_sentiment_styling(self, sentiment: MarketSentiment) -> tuple[str, str]:
        """Get CSS class and color for sentiment"""
        sentiment_styles = {
            MarketSentiment.VERY_BULLISH: ('sentiment-very-bullish', '#27ae60'),
            MarketSentiment.BULLISH: ('sentiment-bullish', '#2ecc71'),
            MarketSentiment.NEUTRAL: ('sentiment-neutral', '#95a5a6'),
            MarketSentiment.BEARISH: ('sentiment-bearish', '#e67e22'),
            MarketSentiment.VERY_BEARISH: ('sentiment-very-bearish', '#e74c3c')
        }
        return sentiment_styles.get(sentiment, ('sentiment-neutral', '#95a5a6'))
    
    def _format_risk_level(self, risk: RiskLevel) -> Dict[str, str]:
        """Format risk level with styling"""
        risk_styles = {
            RiskLevel.CRITICAL: {'level': 'Critical', 'class': 'risk-critical', 'color': '#c0392b'},
            RiskLevel.HIGH: {'level': 'High', 'class': 'risk-high', 'color': '#e74c3c'},
            RiskLevel.MEDIUM: {'level': 'Medium', 'class': 'risk-medium', 'color': '#f39c12'},
            RiskLevel.LOW: {'level': 'Low', 'class': 'risk-low', 'color': '#27ae60'},
            RiskLevel.MINIMAL: {'level': 'Minimal', 'class': 'risk-minimal', 'color': '#2ecc71'}
        }
        return risk_styles.get(risk, risk_styles[RiskLevel.MEDIUM])
    
    def _format_trend(self, trend: TrendDirection) -> Dict[str, str]:
        """Format trend with arrows and colors"""
        trend_styles = {
            TrendDirection.STRONG_UP: {'arrow': '⬆⬆', 'text': 'Strong Up', 'color': '#27ae60'},
            TrendDirection.UP: {'arrow': '⬆', 'text': 'Up', 'color': '#2ecc71'},
            TrendDirection.SIDEWAYS: {'arrow': '➡', 'text': 'Sideways', 'color': '#95a5a6'},
            TrendDirection.DOWN: {'arrow': '⬇', 'text': 'Down', 'color': '#e67e22'},
            TrendDirection.STRONG_DOWN: {'arrow': '⬇⬇', 'text': 'Strong Down', 'color': '#e74c3c'}
        }
        return trend_styles.get(trend, trend_styles[TrendDirection.SIDEWAYS])
    
    def _format_paragraphs(self, text: str) -> str:
        """Format text into HTML paragraphs"""
        if not text:
            return "<p>Analysis not available.</p>"
        
        # Split by double newlines for paragraphs
        paragraphs = text.split('\n\n')
        formatted_paragraphs = []
        
        for para in paragraphs:
            # Clean up the paragraph
            cleaned = para.strip().replace('\n', ' ')
            if cleaned:
                formatted_paragraphs.append(f"<p>{cleaned}</p>")
        
        return '\n'.join(formatted_paragraphs)
    
    def _format_market_summary(self, market_data: Dict[str, Any]) -> Optional[Dict[str, List[Dict]]]:
        """Format market data for summary table"""
        if not market_data:
            return None
        
        # Group by categories
        categories = {
            'Stock Indices': [],
            'Currencies': [],
            'Commodities': [],
            'Interest Rates': []
        }
        
        for symbol, data in market_data.items():
            if data is None:
                continue
            
            data_type = data.get('data_type', '')
            name = data.get('name', symbol)
            current = data.get('current_value', 0)
            daily_change = data.get('daily_change_percent', 0)
            
            item = {
                'name': name,
                'value': f"{current:.2f}",
                'change': f"{daily_change:+.2f}%",
                'change_class': 'positive' if daily_change >= 0 else 'negative'
            }
            
            if data_type == 'stock_index':
                categories['Stock Indices'].append(item)
            elif data_type == 'currency':
                categories['Currencies'].append(item)
            elif data_type == 'commodity':
                categories['Commodities'].append(item)
            elif data_type == 'interest_rate':
                categories['Interest Rates'].append(item)
        
        # Limit to top 5 per category
        for category in categories:
            categories[category] = categories[category][:5]
        
        return categories
    
    def _generate_subject(self, analysis: FinalAnalysis) -> str:
        """Generate email subject line"""
        date_str = analysis.date.strftime("%Y-%m-%d")
        sentiment = analysis.overall_sentiment.value.replace('_', ' ').title()
        
        return f"Daily Market Analysis - {date_str} - {sentiment}"
    
    def _generate_metadata(self, analysis: FinalAnalysis, html_content: str) -> Dict[str, Any]:
        """Generate report metadata"""
        return {
            'analysis_date': analysis.date.isoformat(),
            'generation_time': datetime.utcnow().isoformat(),
            'overall_sentiment': analysis.overall_sentiment.value,
            'confidence_level': analysis.overall_confidence.value,
            'html_size_bytes': len(html_content.encode('utf-8')),
            'sections_included': [
                'executive_summary', 'trend_analysis', 'regional_analysis',
                'risk_assessment', 'predictions', 'recommendations'
            ]
        }
    
    def _generate_fallback_report(self, analysis: FinalAnalysis) -> Dict[str, Any]:
        """Generate basic fallback report"""
        
        simple_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Daily Market Analysis - {analysis.date.strftime('%Y-%m-%d')}</title>
        </head>
        <body style="font-family: Arial, sans-serif; margin: 20px;">
            <h1>Daily Market Analysis Report</h1>
            <p><strong>Date:</strong> {analysis.date.strftime('%B %d, %Y')}</p>
            <p><strong>Status:</strong> Limited report due to technical issues</p>
            
            <h2>Executive Summary</h2>
            <p>{analysis.executive_summary}</p>
            
            <h2>Overall Sentiment</h2>
            <p>{analysis.overall_sentiment.value.replace('_', ' ').title()}</p>
            
            <h2>Key Developments</h2>
            <ul>
                {''.join(f'<li>{dev}</li>' for dev in analysis.key_developments)}
            </ul>
            
            <p><em>Full analysis report generation encountered technical difficulties. 
               This simplified report contains basic information.</em></p>
        </body>
        </html>
        """
        
        return {
            'html_content': simple_html,
            'subject': f"Daily Market Analysis - {analysis.date.strftime('%Y-%m-%d')} - Limited Report",
            'metadata': {'status': 'fallback', 'html_size_bytes': len(simple_html)},
            'size_bytes': len(simple_html.encode('utf-8')),
            'report_id': str(uuid.uuid4())
        }
    
    def _create_html_template(self) -> Template:
        """Create the main HTML email template"""
        
        template_string = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Daily Market Analysis - {{ report_date }}</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 0;
            background-color: #f8f9fa;
            color: #333;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background-color: white;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 28px;
            font-weight: 300;
        }
        .header .date {
            font-size: 14px;
            opacity: 0.9;
            margin-top: 5px;
        }
        .content {
            padding: 30px;
        }
        .section {
            margin-bottom: 35px;
            border-bottom: 1px solid #eee;
            padding-bottom: 25px;
        }
        .section:last-child {
            border-bottom: none;
        }
        .section-title {
            color: #2c3e50;
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 15px;
            padding-left: 15px;
            border-left: 4px solid #3498db;
        }
        .executive-summary {
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .sentiment-badge {
            display: inline-block;
            padding: 8px 16px;
            border-radius: 20px;
            color: white;
            font-weight: 600;
            font-size: 14px;
        }
        .sentiment-very-bullish { background-color: #27ae60; }
        .sentiment-bullish { background-color: #2ecc71; }
        .sentiment-neutral { background-color: #95a5a6; }
        .sentiment-bearish { background-color: #e67e22; }
        .sentiment-very-bearish { background-color: #e74c3c; }
        
        .trends-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        .trend-item {
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }
        .trend-arrow {
            font-size: 24px;
            margin-bottom: 5px;
        }
        
        .risk-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }
        .risk-item {
            padding: 15px;
            border-radius: 8px;
            text-align: center;
            color: white;
            font-weight: 600;
        }
        .risk-critical { background-color: #c0392b; }
        .risk-high { background-color: #e74c3c; }
        .risk-medium { background-color: #f39c12; }
        .risk-low { background-color: #27ae60; }
        .risk-minimal { background-color: #2ecc71; }
        
        .regional-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        .regional-item {
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
        }
        .regional-item h4 {
            margin-top: 0;
            color: #2c3e50;
            border-bottom: 2px solid #3498db;
            padding-bottom: 5px;
        }
        
        .list-item {
            background-color: #f8f9fa;
            margin: 8px 0;
            padding: 12px;
            border-radius: 6px;
            border-left: 4px solid #3498db;
        }
        
        .market-data-table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        .market-data-table th {
            background-color: #34495e;
            color: white;
            padding: 12px;
            text-align: left;
        }
        .market-data-table td {
            padding: 10px 12px;
            border-bottom: 1px solid #eee;
        }
        .market-data-table tr:nth-child(even) {
            background-color: #f8f9fa;
        }
        .positive { color: #27ae60; font-weight: 600; }
        .negative { color: #e74c3c; font-weight: 600; }
        
        .scenarios {
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
        }
        .scenario {
            margin-bottom: 15px;
            padding: 15px;
            background-color: white;
            border-radius: 6px;
            border-left: 4px solid #3498db;
        }
        .scenario-probability {
            font-weight: 600;
            color: #2c3e50;
        }
        
        .footer {
            background-color: #34495e;
            color: #ecf0f1;
            padding: 25px;
            text-align: center;
            font-size: 12px;
        }
        .footer .metadata {
            margin-top: 15px;
            opacity: 0.8;
        }
        
        @media (max-width: 600px) {
            .trends-grid, .risk-grid, .regional-grid {
                grid-template-columns: 1fr;
            }
            .content {
                padding: 20px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <h1>Daily Market Analysis Report</h1>
            <div class="date">{{ report_date }} | Generated {{ timestamp }}</div>
        </div>
        
        <!-- Content -->
        <div class="content">
            <!-- Executive Summary -->
            <div class="section">
                <div class="section-title">Executive Summary</div>
                <div class="executive-summary">
                    {{ executive_summary|safe }}
                    <div style="margin-top: 15px;">
                        <strong>Overall Sentiment:</strong> 
                        <span class="sentiment-badge {{ sentiment_class }}">{{ sentiment }}</span>
                    </div>
                </div>
                
                {% if key_developments %}
                <div style="margin-top: 20px;">
                    <strong>Key Developments:</strong>
                    {% for development in key_developments %}
                    <div class="list-item">{{ development }}</div>
                    {% endfor %}
                </div>
                {% endif %}
            </div>
            
            <!-- Trend Analysis -->
            <div class="section">
                <div class="section-title">Trend Analysis</div>
                <div class="trends-grid">
                    <div class="trend-item">
                        <div class="trend-arrow" style="color: {{ trends.short_term.color }}">
                            {{ trends.short_term.arrow }}
                        </div>
                        <div><strong>Short-term</strong></div>
                        <div>{{ trends.short_term.text }}</div>
                        <div><small>1-4 weeks</small></div>
                    </div>
                    <div class="trend-item">
                        <div class="trend-arrow" style="color: {{ trends.medium_term.color }}">
                            {{ trends.medium_term.arrow }}
                        </div>
                        <div><strong>Medium-term</strong></div>
                        <div>{{ trends.medium_term.text }}</div>
                        <div><small>1-6 months</small></div>
                    </div>
                    <div class="trend-item">
                        <div class="trend-arrow" style="color: {{ trends.long_term.color }}">
                            {{ trends.long_term.arrow }}
                        </div>
                        <div><strong>Long-term</strong></div>
                        <div>{{ trends.long_term.text }}</div>
                        <div><small>6+ months</small></div>
                    </div>
                </div>
                <div style="text-align: center; margin-top: 15px;">
                    <strong>Trend Confidence:</strong> {{ trend_confidence }}
                </div>
            </div>
            
            <!-- Regional Analysis -->
            <div class="section">
                <div class="section-title">Regional Analysis</div>
                <div class="regional-grid">
                    <div class="regional-item">
                        <h4>🇺🇸 United States</h4>
                        {{ us_outlook|safe }}
                    </div>
                    <div class="regional-item">
                        <h4>🇪🇺 European Union</h4>
                        {{ eu_outlook|safe }}
                    </div>
                    <div class="regional-item">
                        <h4>🇨🇳 China</h4>
                        {{ china_outlook|safe }}
                    </div>
                </div>
                <div style="margin-top: 20px;">
                    <h4>Cross-regional Correlations</h4>
                    {{ regional_correlations|safe }}
                </div>
            </div>
            
            <!-- Risk Assessment -->
            <div class="section">
                <div class="section-title">Risk Assessment</div>
                <div class="risk-grid">
                    <div class="risk-item {{ risk_levels.market_volatility.class }}">
                        <div>Market Volatility</div>
                        <div>{{ risk_levels.market_volatility.level }}</div>
                    </div>
                    <div class="risk-item {{ risk_levels.geopolitical.class }}">
                        <div>Geopolitical</div>
                        <div>{{ risk_levels.geopolitical.level }}</div>
                    </div>
                    <div class="risk-item {{ risk_levels.inflation.class }}">
                        <div>Inflation</div>
                        <div>{{ risk_levels.inflation.level }}</div>
                    </div>
                    <div class="risk-item {{ risk_levels.currency.class }}">
                        <div>Currency</div>
                        <div>{{ risk_levels.currency.level }}</div>
                    </div>
                    <div class="risk-item {{ risk_levels.systemic.class }}">
                        <div>Systemic</div>
                        <div>{{ risk_levels.systemic.level }}</div>
                    </div>
                </div>
            </div>
            
            <!-- Market Data Summary -->
            {% if market_summary %}
            <div class="section">
                <div class="section-title">Market Data Summary</div>
                {% for category, items in market_summary.items() %}
                {% if items %}
                <h4>{{ category }}</h4>
                <table class="market-data-table">
                    <thead>
                        <tr>
                            <th>Instrument</th>
                            <th>Value</th>
                            <th>Daily Change</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for item in items %}
                        <tr>
                            <td>{{ item.name }}</td>
                            <td>{{ item.value }}</td>
                            <td class="{{ item.change_class }}">{{ item.change }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
                {% endif %}
                {% endfor %}
            </div>
            {% endif %}
            
            <!-- Predictions -->
            {% if prediction_scenarios %}
            <div class="section">
                <div class="section-title">Predictive Scenarios</div>
                <div class="scenarios">
                    {% for scenario in prediction_scenarios %}
                    <div class="scenario">
                        <div class="scenario-probability">
                            {{ scenario.scenario_name }} ({{ (scenario.probability * 100)|round|int }}% probability)
                        </div>
                        <div>{{ scenario.description }}</div>
                    </div>
                    {% endfor %}
                </div>
            </div>
            {% endif %}
            
            <!-- Actionable Intelligence -->
            <div class="section">
                <div class="section-title">Actionable Intelligence</div>
                
                {% if sectors_to_watch %}
                <h4>Sectors to Watch</h4>
                {% for sector in sectors_to_watch %}
                <div class="list-item">{{ sector }}</div>
                {% endfor %}
                {% endif %}
                
                {% if potential_catalysts %}
                <h4>Potential Market Catalysts</h4>
                {% for catalyst in potential_catalysts %}
                <div class="list-item">{{ catalyst }}</div>
                {% endfor %}
                {% endif %}
                
                {% if recommendations %}
                <h4>Recommendations</h4>
                {% for recommendation in recommendations %}
                <div class="list-item">{{ recommendation }}</div>
                {% endfor %}
                {% endif %}
                
                {% if opportunities %}
                <h4>Opportunities</h4>
                {% for opportunity in opportunities %}
                <div class="list-item">{{ opportunity }}</div>
                {% endfor %}
                {% endif %}
                
                {% if risk_mitigation %}
                <h4>Risk Mitigation</h4>
                {% for mitigation in risk_mitigation %}
                <div class="list-item">{{ mitigation }}</div>
                {% endfor %}
                {% endif %}
            </div>
        </div>
        
        <!-- Footer -->
        <div class="footer">
            <div>
                This report is generated automatically using AI analysis of multiple data sources.
                <br>
                Analysis confidence: {{ confidence }} | Processing time: {{ processing_time }}s | Data sources: {{ data_sources }}
            </div>
            <div class="metadata">
                Report ID: {{ report_id }} | Next report: {{ next_date }} 10:00 AM UTC+1
                <br>
                Generated by Market Analysis AI System
            </div>
        </div>
    </div>
</body>
</html>
        """
        
        return Template(template_string)