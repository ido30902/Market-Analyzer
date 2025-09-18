# Market Analysis AI System - Setup Guide

This guide will walk you through setting up the Market Analysis AI System from scratch.

## 📋 Prerequisites

### System Requirements

- **Operating System**: Windows 10+, macOS 10.14+, or Linux
- **Python**: 3.9 or higher
- **Memory**: 2GB RAM minimum, 4GB recommended
- **Storage**: 5GB free space minimum
- **Network**: Stable internet connection for API access

### Required Services & API Keys

1. **MongoDB Database**

   - Local installation OR cloud service (MongoDB Atlas)
   - Version 4.4 or higher

2. **Perplexity AI API Key**

   - Sign up at: https://www.perplexity.ai/
   - Get API key from dashboard
   - Required for research agents

3. **Anthropic Claude API Key**

   - Sign up at: https://console.anthropic.com/
   - Get API key from console
   - Required for final analysis

4. **Email SMTP Server**

   - Gmail, Outlook, or custom SMTP server
   - App password for Gmail (not regular password)

5. **FRED API Key** (Optional but recommended)
   - Sign up at: https://fred.stlouisfed.org/
   - Free economic data access

## 🚀 Installation Steps

### Step 1: Download and Setup

```bash
# Clone or download the project
git clone <repository-url>
cd market-analysis-ai

# OR download and extract ZIP file
```

### Step 2: Install Dependencies

```bash
# Run automated installation
python scripts/install.py

# OR install manually:
pip install -r requirements.txt
```

### Step 3: Configure Environment

```bash
# Copy configuration template
cp env.example .env

# Edit with your settings
nano .env  # Linux/Mac
# OR
notepad .env  # Windows
```

**Required Configuration:**

```env
# API Keys
PERPLEXITY_API_KEY=your_perplexity_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here
FRED_API_KEY=your_fred_key_here

# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
FROM_EMAIL=your_email@gmail.com
RECIPIENT_EMAILS=["recipient@example.com"]

# Database (use default for local MongoDB)
MONGODB_URL=mongodb://localhost:27017/
```

### Step 4: Setup Database

```bash
# Install MongoDB locally (if not using cloud)
# Windows: Download from https://www.mongodb.com/try/download/community
# Mac: brew install mongodb-community
# Linux: Follow official MongoDB installation guide

# Start MongoDB service
# Windows: Start MongoDB service from Services
# Mac/Linux: brew services start mongodb-community
# OR: mongod

# Setup database collections
python scripts/setup_mongodb.py
```

### Step 5: Test Configuration

```bash
# Test all components
python main.py test

# Expected output:
# ✅ Configuration loaded: Market Analysis AI System v1.0.0
# ✅ Configuration validation passed
# ✅ Components initialized successfully
# ✅ Database connection successful
# ✅ Primary SMTP configuration working
# ✅ Market data collection successful: X data points
```

### Step 6: Run First Analysis

```bash
# Run single analysis
python main.py run

# Expected output:
# ✅ Analysis completed successfully
#    Execution time: XXXs
#    Research reports: 4
#    Market data points: XX
#    Email sent: Yes
```

## 📧 Email Configuration Examples

### Gmail Setup

```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_16_char_app_password
SMTP_USE_TLS=true
```

**Note**: Use App Password, not regular password. Enable 2FA and generate App Password in Google Account settings.

### Outlook/Hotmail Setup

```env
SMTP_SERVER=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USERNAME=your_email@outlook.com
SMTP_PASSWORD=your_password
SMTP_USE_TLS=true
```

### Custom SMTP Setup

```env
SMTP_SERVER=mail.yourdomain.com
SMTP_PORT=587
SMTP_USERNAME=your_username
SMTP_PASSWORD=your_password
SMTP_USE_TLS=true
```

## 🗄️ Database Configuration

### Local MongoDB

```env
MONGODB_URL=mongodb://localhost:27017/
DATABASE_NAME=market_analysis
```

### MongoDB Atlas (Cloud)

```env
MONGODB_URL=mongodb+srv://username:password@cluster.mongodb.net/
DATABASE_NAME=market_analysis
```

### Docker MongoDB

```bash
# Run MongoDB in Docker
docker run -d -p 27017:27017 --name mongodb mongo:latest

# Use default local configuration
MONGODB_URL=mongodb://localhost:27017/
```

## ⏰ Scheduling Configuration

### Basic Scheduling

```env
# Execute at 10:00 AM UTC+1 on weekdays
EXECUTION_HOUR=10
EXECUTION_MINUTE=0
RUN_ON_WEEKENDS=false
```

### Advanced Scheduling

```env
# Execute at 9:30 AM UTC+1 including weekends
EXECUTION_HOUR=9
EXECUTION_MINUTE=30
RUN_ON_WEEKENDS=true

# Retry settings
MAX_RETRY_ATTEMPTS=3
RETRY_INTERVAL_MINUTES=30
```

## 🏃 Running the System

### One-time Execution

```bash
# Run analysis once
python main.py run

# Run with debug output
python main.py run --debug
```

### Scheduled Daemon

```bash
# Start as background service
python main.py daemon

# Stop with Ctrl+C or system signal
```

### System Monitoring

```bash
# Check system status
python main.py status

# Check logs
tail -f logs/market_analysis.log
tail -f logs/errors.log
```

## 🔧 Troubleshooting

### Common Issues

**1. Configuration Validation Failed**

```bash
# Check your .env file
python main.py test

# Verify required fields are set
cat .env | grep -E "(API_KEY|SMTP|EMAIL)"
```

**2. Database Connection Failed**

```bash
# Check MongoDB is running
mongod --version
mongo --eval "db.runCommand({connectionStatus: 1})"

# Setup database
python scripts/setup_mongodb.py
```

**3. Email Delivery Failed**

```bash
# Test email configuration
python main.py test

# Check SMTP settings and credentials
# For Gmail: Ensure App Password is used
# For corporate email: Check firewall/proxy settings
```

**4. AI API Errors**

```bash
# Verify API keys are correct
# Check API key permissions and credits
# Review rate limiting settings in .env
```

**5. Import Errors**

```bash
# Reinstall dependencies
pip install -r requirements.txt

# Check Python version
python --version  # Should be 3.9+
```

### Log Analysis

Check logs for detailed error information:

```bash
# Main application log
tail -n 100 logs/market_analysis.log

# Error-specific log
tail -n 50 logs/errors.log

# Performance metrics
tail -n 20 logs/performance.log
```

### Performance Issues

If analysis takes too long:

1. **Check network connectivity** - API calls require stable internet
2. **Verify API rate limits** - Increase delays if hitting limits
3. **Monitor system resources** - Ensure adequate memory/CPU
4. **Review cache settings** - Increase cache duration to reduce API calls

## 🔒 Security Best Practices

### API Key Security

- Never commit `.env` file to version control
- Use environment variables in production
- Rotate API keys regularly
- Monitor API usage for unauthorized access

### Email Security

- Use strong passwords and 2FA
- Consider dedicated email account for system
- Monitor sent emails for delivery issues
- Use TLS encryption for SMTP connections

### Database Security

- Use authentication for MongoDB in production
- Implement network security (firewall rules)
- Regular backup of analysis data
- Monitor database access logs

## 📈 Production Deployment

### System Service (Linux)

Create systemd service file:

```bash
sudo nano /etc/systemd/system/market-analysis.service
```

```ini
[Unit]
Description=Market Analysis AI System
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/market-analysis-ai
ExecStart=/usr/bin/python3 main.py daemon
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable market-analysis.service
sudo systemctl start market-analysis.service

# Check status
sudo systemctl status market-analysis.service
```

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "main.py", "daemon"]
```

```bash
# Build and run
docker build -t market-analysis .
docker run -d --env-file .env market-analysis
```

### Cloud Deployment

For cloud deployment (AWS, GCP, Azure):

1. **Use managed MongoDB** (Atlas, DocumentDB, CosmosDB)
2. **Set environment variables** in cloud service
3. **Configure monitoring** and alerting
4. **Setup backup** and disaster recovery
5. **Implement CI/CD** for updates

## 📞 Getting Help

### Self-Help Resources

1. Check `README.md` for detailed documentation
2. Review log files in `logs/` directory
3. Run `python main.py test` for diagnostics
4. Check configuration with `python main.py status`

### Common Commands

```bash
# Quick system check
python main.py test

# View system status
python main.py status

# Run analysis with debug
python main.py run --debug

# Check logs
ls -la logs/
```

### Support Information

- Project documentation: `README.md`
- Configuration reference: `env.example`
- Error logs: `logs/errors.log`
- Performance logs: `logs/performance.log`

---

**Congratulations!** 🎉

Your Market Analysis AI System is now ready to deliver professional market intelligence reports daily at 10:00 AM UTC+1!
