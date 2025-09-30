# 🎯 Pump.Fun - KOL Tracker 

<img width="582" height="289" alt="Screenshot 2025-10-01 at 01 56 07" src="https://github.com/user-attachments/assets/c6457bbf-ec9d-4c21-ad49-eff6eff6a010" />


## 🏗️ Architecture Overview

```mermaid
flowchart LR
    subgraph "KOL Tracker System"
        A[API Layer] --> B[Service Layer]
        B --> C[Data Layer]
        C --> D[Analytics Engine]
        D --> E[Scoring Engine]
        E --> F[Reporting Module]
    end
    
    G[Pump.fun API] --> A
    F --> H[End Users]
```

## 📌 Overview
The KOL (Key Opinion Leader) Tracker is a sophisticated tool designed to identify and analyze influential traders on the Pump.fun platform. It provides comprehensive insights into trading activities, identifies potential market movers, and helps users discover profitable trading patterns.

## 🌟 Key Features

### 📊 Core Functionality
```mermaid
pie title Core Functionality
    "Data Collection" : 25
    "Trader Profiling" : 30
    "Analytics" : 25
    "Scoring" : 20
```

- **Real-time Data Collection**: Fetches and processes live trade data from Pump.fun's API
- **Advanced Trader Profiling**: Tracks and analyzes individual trader activities with detailed metrics
- **Comprehensive Analytics**: Provides in-depth analysis of trading patterns and behaviors
- **Smart Scoring System**: Implements a weighted algorithm to rank traders based on multiple factors

### 📈 Advanced Analytics
- **Volume Analysis**: Tracks trading volume across different timeframes
- **Trade Frequency**: Monitors trading activity patterns
- **Token Diversity**: Analyzes portfolio diversification
- **Buy/Sell Ratio**: Evaluates trading strategy through buy/sell patterns
- **Price Impact**: Measures potential market influence of trades

### 🎯 KOL Identification
```mermaid
graph LR
    A[Trade Data] --> B[Scoring Engine]
    B --> C[KOL Metrics]
    C --> D[Performance Score]
    C --> E[Influence Score]
    C --> F[Risk Score]
    D & E & F --> G[Composite KOL Score]
```

- **Scoring Algorithm**: Combines multiple metrics to identify potential KOLs
  ```mermaid
  pie title Scoring Weights
      "Trade Volume" : 30
      "Win Rate" : 25
      "Consistency" : 20
      "Portfolio Diversity" : 15
      "Market Impact" : 10
  ```
- **Trend Detection**: Identifies emerging trends in trading behavior
- **Risk Assessment**: Evaluates risk profiles of traders
- **Performance Tracking**: Monitors trader performance over time

## 🛠 Technical Implementation

### Data Collection
```mermaid
sequenceDiagram
    participant C as Client
    participant A as API Gateway
    participant S as Pump.fun API
    
    C->>A: Request Trade Data
    A->>S: Forward Request
    S-->>A: Return Raw Data
    A->>A: Validate & Process
    A-->>C: Return Formatted Data
```

- **API Integration**: Connects to Pump.fun's frontend API
- **Rate Limiting**: Implements intelligent rate limiting and retry mechanisms
- **Data Validation**: Ensures data integrity and consistency

### Data Processing
```mermaid
flowchart LR
    A[Raw Trade Data] --> B[Normalization]
    B --> C[Enrichment]
    C --> D[Aggregation]
    D --> E[Time-series Analysis]
    E --> F[Pattern Recognition]
    F --> G[Processed Data Store]
```

- **Trade Normalization**: Standardizes trade data for analysis
- **Time-series Analysis**: Processes temporal trading patterns
- **Statistical Modeling**: Applies statistical methods to identify significant patterns

### Output Generation
- **Formatted Reports**: Generates easy-to-read console output
- **Structured Data**: Provides machine-readable JSON output
- **Visual Indicators**: Uses emojis and formatting for better readability

## 📋 Usage Examples

### Basic Usage
```bash
python kol_tracker.py
```

### Advanced Options
```bash
# Track top 20 traders with at least 5 trades and 10 SOL volume
python kol_tracker.py --limit 20 --min-trades 5 --min-volume 10
```

## 📊 Output Format

```mermaid
classDiagram
    class KOLReport {
        +str wallet_address
        +str name
        +float score
        +dict metrics
        +list[Trade] recent_trades
        +generate_report()
        +export_json()
    }
    
    class Trade {
        +str tx_hash
        +str token_address
        +float amount
        +float price
        +datetime timestamp
        +str type
    }
    
    KOLReport "1" -- "*" Trade
```

The tool generates comprehensive reports including:
- **Summary Statistics**: Overview of analyzed data
- **Leaderboard**: Ranked list of traders
- **Detailed Analysis**: In-depth look at top traders' activities
- **Trade History**: Recent trades with detailed information

## 🔍 Metrics Tracked

### Trader Metrics
- Total trades
- Buy/Sell ratio
- Trading volume
- Token diversity
- Activity frequency
- Historical performance

### Market Metrics
- Token price movements
- Volume trends
- Market impact
- Liquidity analysis

## 🚀 Future Enhancements
- Web-based dashboard
- Real-time alerts
- Advanced machine learning models
- Social media integration
- Portfolio tracking

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

### Key Metrics Tracked
1. **Trade Activity**
   - Total number of trades
   - Trade frequency
   - Recent activity

2. **Volume Analysis**
   - Total trading volume (in SOL)
   - Average trade size
   - Volume trend over time

3. **Diversity**
   - Number of unique tokens traded
   - Distribution across different tokens
   - Diversity trend over time

4. **Trading Behavior**
   - Buy/Sell ratio
   - Holding period analysis
   - Profitability metrics

## Implementation Details

### Data Structures

#### Trade
```python
@dataclass
class Trade:
    signature: str
    mint: str
    sol_amount: int  # in lamports
    token_amount: int
    is_buy: bool
    user: str
    timestamp: int
    symbol: str
    image_uri: str
    slot: int
```

### Core Classes

#### PumpFunAPI
Handles all interactions with the Pump.fun API, including rate limiting and request management.

#### KOLTracker
Main class that implements the KOL identification and analysis logic.

### Scoring Algorithm
Traders are scored based on the following weighted factors:

1. **Trade Activity (30%)**: Number and frequency of trades
2. **Trading Volume (30%)**: Total volume of trades in SOL
3. **Diversity (20%)**: Number of unique tokens traded
4. **Buy/Sell Balance (20%)**: Balance between buying and selling activity
5. **Trend Analysis (20%)**: Recent trends in trading activity and volume

### Trend Analysis
The system analyzes trends across different time windows (1 hour, 1 day, 1 week) to identify:
- Increasing/decreasing trade frequency
- Volume trends
- Diversification patterns
- Changes in trading behavior

## Usage

### Basic Usage
```python
from kol_tracker import PumpFunAPI, KOLTracker

# Initialize the API client and tracker
api = PumpFunAPI()
tracker = KOLTracker(api)

# Get top 10 traders with at least 5 trades and 10 SOL volume
top_traders = tracker.identify_top_traders(limit=10, min_trades=5, min_volume=10)

# Print results
for i, trader in enumerate(top_traders, 1):
    print(f"{i}. {trader['address']} - Score: {trader['score']:.2f}")
```

### Advanced Usage
```python
# Get detailed information about a specific trader
trader_id = "some_wallet_address"
trader_metrics = tracker.analyze_trends(trader_id)

# Get advanced metrics
advanced_metrics = {}
tracker.calculate_advanced_metrics(trader_id, advanced_metrics)
```

## Customization

### Adjusting Weights
You can modify the scoring weights by changing the constants at the top of the file:
```python
# Constants for scoring
TRADE_ACTIVITY_WEIGHT = 0.3
VOLUME_WEIGHT = 0.3
DIVERSITY_WEIGHT = 0.2
BALANCE_WEIGHT = 0.2
TREND_WEIGHT = 0.2
```

### Trend Analysis Windows
Adjust the time windows for trend analysis by modifying the `TREND_WINDOWS` constant:
```python
# Time windows for trend analysis (in seconds)
TREND_WINDOWS = [
    3600,    # 1 hour
    86400,   # 1 day
    604800,  # 1 week
]
```

## Error Handling
The system includes comprehensive error handling for:
- API rate limiting
- Network issues
- Invalid or missing data
- Unexpected response formats

## Dependencies
- Python 3.8+
- `requests`
- `dataclasses`
- `typing`
- `time`
- `statistics`
- `datetime`
- `collections`

## Future Enhancements
1. **Machine Learning Integration**: Predictive modeling of trader performance
2. **Social Media Integration**: Correlate trading activity with social media presence
3. **Portfolio Analysis**: Track performance of tokens after being traded by KOLs
4. **Real-time Alerts**: Notifications for significant trading activity
5. **Enhanced Visualization**: Interactive dashboards and charts

## License
This project is licensed under the MIT License - see the LICENSE file for details.
