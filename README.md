# Market Analysis AI System

A comprehensive, fully autonomous Python system that conducts daily market research using specialized AI agents, synthesizes findings, and delivers professional HTML-formatted reports via email at 10:00 AM (UTC+1).

## 🌟 Features

- **Autonomous Operation**: Fully automated daily market analysis with error recovery
- **Multi-Source Data Collection**: Yahoo Finance, FRED API for comprehensive market data
- **Specialized AI Agents**: Four distinct AI research agents powered by Perplexity AI
- **Advanced Final Analysis**: Claude AI synthesizes all research into comprehensive reports
- **Professional Email Reports**: HTML-formatted reports with rich visualizations
- **Robust Error Handling**: Automatic retries, fallback mechanisms, and health monitoring
- **MongoDB Integration**: Comprehensive data storage and historical analysis
- **Flexible Scheduling**: Configurable execution times with retry logic

## 🏗️ System Architecture

### Data Collection Layer

- **Yahoo Finance Collector**: Stock indices, currencies, commodities, volatility data
- **FRED Collector**: Economic indicators, interest rates, inflation data

### AI Research Agents (Perplexity-powered)

1. **Statistical Market Data Agent**: Quantitative analysis of market movements
2. **Political Overview Agent**: Political developments affecting markets
3. **Commodities & Raw Materials Agent**: Supply/demand analysis and geopolitical impacts
4. **Financial & Political News Agent**: Market-relevant news synthesis

### Final Analysis (Claude-powered)

- Synthesizes all research inputs
- Provides trend analysis (short/medium/long-term)
- Regional analysis (US, EU, China)
- Risk assessment across multiple categories
- Predictive scenarios with confidence intervals
- Actionable intelligence and recommendations

### Delivery System

- Professional HTML email reports
- Mobile-responsive design
- Automatic fallback to plain text
- Delivery confirmation and retry logic

## 📋 Prerequisites

- Python 3.9+
- MongoDB 4.4+
- SMTP email server access
- Required API keys:
  - Perplexity AI API key
  - Anthropic Claude API key
  - FRED API key (optional but recommended)

## 🚀 Quick Start

### 1. Installation

```bash
# Clone repository
git clone <repository-url>
cd market-analysis-ai

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy configuration template
cp env.example .env

# Edit configuration with your values
nano .env
```

**Required Configuration:**

- `PERPLEXITY_API_KEY`: Your Perplexity AI API key
- `ANTHROPIC_API_KEY`: Your Anthropic Claude API key
- `SMTP_*`: Email server configuration
- `RECIPIENT_EMAILS`: List of email recipients
- `MONGODB_URL`: MongoDB connection string

### 3. Database Setup

```bash
# Start MongoDB (if running locally)
mongod

# The system will automatically create necessary collections
```

### 4. Test Configuration

```bash
# Test all components
python main.py test

# Check system status
python main.py status
```

### 5. Run Analysis

```bash
# Run once
python main.py run

# Run as daemon (scheduled)
python main.py daemon
```

## 📖 Usage

### Command Line Interface

```bash
# Run as scheduled daemon
python main.py daemon

# Run single analysis
python main.py run

# Check system status
python main.py status

# Test configuration
python main.py test

# Enable debug mode
python main.py run --debug

# Set custom log level
python main.py daemon --log-level DEBUG
```

### Configuration Options

Edit `.env` file to customize:

```env
# Execution timing
EXECUTION_HOUR=10
EXECUTION_MINUTE=0

# Retry behavior
MAX_RETRY_ATTEMPTS=3
RETRY_INTERVAL_MINUTES=30

# Weekend execution
RUN_ON_WEEKENDS=false

# Data sources
FRED_API_KEY=your_key  # Optional but recommended
```

## 📊 Data Sources

### Market Data

- **Stock Indices**: S&P 500, NASDAQ, Dow Jones, EURO STOXX 50, FTSE 100, DAX, Shanghai Composite
- **Currencies**: USD/EUR, USD/CNY, EUR/CNY, GBP/USD, USD/JPY
- **Commodities**: Gold, Silver, Oil (WTI/Brent), Natural Gas, Copper, Agricultural products
- **Volatility**: VIX, VSTOXX

### Economic Indicators

- **Inflation**: CPI, PCE (US), HICP (EU)
- **Employment**: Unemployment rates, Nonfarm payrolls
- **Interest Rates**: Fed funds, Treasury yields, ECB rates
- **Economic Activity**: GDP, Industrial production, Retail sales

## 🤖 AI Analysis Framework

### Research Agent Prompts

Each agent uses specialized prompts designed for:

- **Statistical Agent**: Quantitative analysis with confidence scores
- **Political Agent**: Geopolitical impact assessment
- **Commodities Agent**: Supply/demand and risk analysis
- **News Agent**: Market-relevant news synthesis

### Final Analysis Integration

Claude AI provides:

- Executive summary with sentiment analysis
- Multi-timeframe trend analysis
- Regional market assessments
- Comprehensive risk evaluation
- Predictive scenarios with probabilities
- Actionable recommendations

## 📧 Email Reports

### Report Structure

- **Executive Summary**: Key developments and sentiment
- **Trend Analysis**: Short/medium/long-term outlooks
- **Regional Analysis**: US, EU, China market conditions
- **Risk Assessment**: 5-category risk evaluation
- **Market Data Summary**: Key instrument performance
- **Actionable Intelligence**: Sectors to watch, catalysts, recommendations

### Email Features

- Mobile-responsive HTML design
- Risk-color coding
- Trend arrows and indicators
- Professional formatting
- Plain text fallback
- Delivery confirmation

## 🔧 System Components

### Database Schema

- `market_data`: Historical price and indicator data
- `research_reports`: Individual AI agent outputs
- `final_analyses`: Comprehensive daily reports
- `email_logs`: Delivery tracking and metrics
- `system_metrics`: Performance monitoring

### Error Handling

- **API Failures**: Exponential backoff, cached data usage
- **AI Agent Failures**: Graceful degradation with available agents
- **Database Issues**: Local file backup with email alerts
- **Email Failures**: Multiple SMTP servers, retry logic

### Monitoring

- Comprehensive logging (DEBUG/INFO/ERROR levels)
- Performance metrics tracking
- Health check notifications
- System resource monitoring

## 🛠️ Development

### Project Structure

```
market-analysis-ai/
├── src/
│   ├── config/          # Configuration management
│   ├── database/        # MongoDB models and repositories
│   ├── data_collection/ # Market data collectors
│   ├── ai_agents/       # Research and analysis agents
│   ├── email_reports/   # Report generation and delivery
│   ├── core/           # Main orchestrator and scheduler
│   └── utils/          # Utilities and logging
├── logs/               # Application logs
├── cache/              # API response cache
├── main.py            # Application entry point
├── requirements.txt   # Python dependencies
└── README.md         # This file
```

### Adding New Data Sources

1. Create collector class inheriting from `BaseDataCollector`
2. Implement required methods: `collect_data()`, `parse_response()`
3. Add to orchestrator initialization
4. Update database models if needed

### Customizing AI Agents

1. Extend `BaseAIAgent` or `PerplexityAgent`
2. Implement `conduct_research()` and `create_prompt()` methods
3. Add to agent registry in orchestrator
4. Configure prompt templates for specific analysis needs

## 📈 Performance

### Typical Execution Times

- Data Collection: 30-60 seconds
- AI Research Agents: 2-4 minutes (parallel execution)
- Final Analysis: 1-2 minutes
- Report Generation: 10-20 seconds
- **Total**: 4-7 minutes

### Resource Usage

- Memory: 200-500 MB typical usage
- Storage: ~1GB per year for historical data
- Network: ~50MB per execution (API calls)

## 🔒 Security

### Data Protection

- Encrypted storage of sensitive configuration
- Secure API key management via environment variables
- No storage of personal financial data

### Email Security

- TLS encryption for SMTP connections
- Configurable authentication methods
- Backup SMTP server support

## 🐛 Troubleshooting

### Common Issues

**Configuration Validation Fails**

```bash
# Check configuration
python main.py test

# Verify environment variables
cat .env | grep -v '^#'
```

**Database Connection Issues**

```bash
# Check MongoDB status
mongod --version
mongo --eval "db.runCommand({connectionStatus: 1})"
```

**Email Delivery Problems**

```bash
# Test SMTP configuration
python main.py test

# Check logs for specific errors
tail -f logs/errors.log
```

**AI API Failures**

- Verify API keys are valid and have sufficient credits
- Check rate limiting and retry settings
- Review API endpoint URLs and parameters

### Logging

Logs are stored in `logs/` directory:

- `market_analysis.log`: General application logs
- `errors.log`: Error-specific logs
- `performance.log`: Execution metrics

## 📄 License

This project is proprietary software. All rights reserved.

## 🤝 Support

For support, feature requests, or bug reports, please contact the development team.

---

**Market Analysis AI System** - Delivering professional market intelligence through autonomous AI research and analysis.
