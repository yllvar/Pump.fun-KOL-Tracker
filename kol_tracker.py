import requests
from typing import Dict, List, Any, Optional, Tuple, Set
import json
import time
import statistics
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque

# Constants for scoring
TRADE_ACTIVITY_WEIGHT = 0.3
VOLUME_WEIGHT = 0.3
DIVERSITY_WEIGHT = 0.2
BALANCE_WEIGHT = 0.2
TREND_WEIGHT = 0.2  # New weight for trend analysis

# Time windows for trend analysis (in seconds)
TREND_WINDOWS = [
    3600,    # 1 hour
    86400,   # 1 day
    604800,  # 1 week
]

@dataclass
class Trade:
    """Represents a single trade"""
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
    
    @property
    def sol_amount_float(self) -> float:
        return self.sol_amount / 1_000_000_000  # Convert lamports to SOL
        
    @property
    def token_amount_formatted(self) -> str:
        """Format token amount to a human-readable string"""
        if self.token_amount >= 1_000_000_000:
            return f"{self.token_amount / 1_000_000_000:,.2f}B"
        elif self.token_amount >= 1_000_000:
            return f"{self.token_amount / 1_000_000:,.2f}M"
        elif self.token_amount >= 1_000:
            return f"{self.token_amount / 1_000:,.2f}K"
        return f"{self.token_amount:,.2f}"
        
    @property
    def price_per_token(self) -> float:
        """Calculate price per token in SOL"""
        if self.token_amount == 0:
            return 0
        return self.sol_amount_float / (self.token_amount / 1_000_000_000)  # Assuming 9 decimals
        
    def to_dict(self) -> dict:
        """Convert Trade object to a dictionary for JSON serialization"""
        return {
            'signature': self.signature,
            'mint': self.mint,
            'sol_amount': self.sol_amount,
            'sol_amount_formatted': f"{self.sol_amount_float:.6f}",
            'token_amount': self.token_amount,
            'token_amount_formatted': self.token_amount_formatted,
            'is_buy': self.is_buy,
            'user': self.user,
            'timestamp': self.timestamp,
            'datetime': datetime.fromtimestamp(self.timestamp).strftime('%Y-%m-%d %H:%M:%S'),
            'symbol': self.symbol,
            'image_uri': self.image_uri,
            'slot': self.slot,
            'price_per_token': self.price_per_token,
            'price_per_token_formatted': f"{self.price_per_token:.8f} SOL"
        }

# Base URL for Pump.fun API (using frontend API)
PUMP_FUN_API = "https://frontend-api-v3.pump.fun"

class PumpFunAPI:
    """API client for interacting with Pump.fun's API"""
    def __init__(self, base_url: str = PUMP_FUN_API):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json',
            'Referer': 'https://pump.fun/',
            'Origin': 'https://pump.fun'
        })
        self._rate_limit_remaining = 50  # Default rate limit
        self._rate_limit_reset = 60  # Default reset time in seconds
        self._last_request_time = 0
    
    def _handle_rate_limit(self):
        """Handle rate limiting with exponential backoff"""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        
        # Respect rate limits
        if self._rate_limit_remaining <= 0:
            sleep_time = max(0, self._rate_limit_reset - time_since_last + 1)
            if sleep_time > 0:
                print(f"Rate limit reached. Sleeping for {sleep_time:.1f} seconds...")
                time.sleep(sleep_time)
        
        # Ensure we don't make requests too quickly
        min_interval = 0.1  # 100ms between requests
        if time_since_last < min_interval:
            time.sleep(min_interval - time_since_last)
            
        self._last_request_time = time.time()
    
    def _update_rate_limits(self, headers: Dict[str, str]):
        """Update rate limit information from response headers"""
        if 'x-ratelimit-remaining' in headers:
            try:
                self._rate_limit_remaining = int(headers['x-ratelimit-remaining'])
                self._rate_limit_reset = int(headers.get('x-ratelimit-reset', 60))
            except (ValueError, TypeError):
                pass
    
    def get_latest_trades(self, limit: int = 10) -> List[Trade]:
        """Get the latest trades from Pump.fun"""
        self._handle_rate_limit()
        
        try:
            print(f"Fetching latest {limit} trades from {self.base_url}/trades/latest...")
            response = self.session.get(
                f"{self.base_url}/trades/latest",
                params={'limit': limit},
                timeout=30
            )
            
            self._update_rate_limits(response.headers)
            
            print(f"Status code: {response.status_code}")
            print(f"Response headers: {response.headers}")
            response.raise_for_status()
            
            data = response.json()
            
            # Convert raw trade data to Trade objects
            trades = []
            if isinstance(data, dict):
                if 'items' in data:
                    raw_trades = data['items']
                elif 'trades' in data:
                    raw_trades = data['trades']
                elif 'data' in data:
                    raw_trades = data['data']
                else:
                    raw_trades = [data]  # Wrap in a list if single trade
            elif isinstance(data, list):
                raw_trades = data
            else:
                print(f"Unexpected response format: {type(data)}")
                return []
            
            # Convert to Trade objects
            for trade_data in raw_trades:
                try:
                    trade = Trade(
                        signature=trade_data.get('signature', ''),
                        mint=trade_data.get('mint', ''),
                        sol_amount=int(trade_data.get('sol_amount', 0)),
                        token_amount=int(trade_data.get('token_amount', 0)),
                        is_buy=trade_data.get('is_bow', trade_data.get('is_buy', False)),  # Handle both is_bow and is_buy for backward compatibility
                        user=trade_data.get('user', ''),
                        timestamp=int(trade_data.get('timestamp', 0)),
                        symbol=trade_data.get('symbol', 'UNKNOWN'),
                        image_uri=trade_data.get('image_uri', ''),
                        slot=int(trade_data.get('slot', 0))
                    )
                    trades.append(trade)
                except (ValueError, TypeError) as e:
                    print(f"Error parsing trade: {e}")
            
            if not trades:
                print("No valid trades found in the response.")
            
            return trades
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching latest trades: {e}")
            return []
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON response: {e}")
            return []
        except Exception as e:
            print(f"Unexpected error: {e}")
            return []


class KOLTracker:
    """Tracks and analyzes trading activity to identify potential KOLs"""
    
    def __init__(self, api: Optional[PumpFunAPI] = None):
        self.api = api or PumpFunAPI()
        self.trade_history: Dict[str, List[Trade]] = defaultdict(list)
        self.user_metrics: Dict[str, Dict[str, Any]] = defaultdict(dict)
        self.token_metrics: Dict[str, Dict[str, Any]] = defaultdict(dict)
        self.last_updated: float = 0
        self.historical_data: List[Dict[str, Any]] = []
        self._initialize_metrics()
    
    def _initialize_metrics(self):
        """Initialize metrics for trend analysis"""
        self.metrics = {
            'total_volume': 0.0,
            'total_trades': 0,
            'unique_traders': set(),
            'unique_tokens': set(),
            'volume_by_token': defaultdict(float),
            'volume_by_trader': defaultdict(float),
            'trades_by_trader': defaultdict(int),
            'trades_by_token': defaultdict(int),
            'buy_volume': 0.0,
            'sell_volume': 0.0,
            'buy_count': 0,
            'sell_count': 0,
            'timestamp': int(time.time())
        }
    
    def update_metrics(self, trades: List[Trade]):
        """Update metrics with new trades"""
        current_time = time.time()
        
        # Reset metrics if it's been more than 1 hour since last update
        if current_time - self.last_updated > 3600:
            self._initialize_metrics()
        
        for trade in trades:
            # Update trade history
            self.trade_history[trade.user].append(trade)
            
            # Update metrics
            sol_amount = trade.sol_amount_float
            self.metrics['total_volume'] += sol_amount
            self.metrics['total_trades'] += 1
            self.metrics['unique_traders'].add(trade.user)
            self.metrics['unique_tokens'].add(trade.symbol)
            self.metrics['volume_by_token'][trade.symbol] += sol_amount
            self.metrics['volume_by_trader'][trade.user] += sol_amount
            self.metrics['trades_by_token'][trade.symbol] += 1
            self.metrics['trades_by_trader'][trade.user] += 1
            
            if trade.is_buy:
                self.metrics['buy_volume'] += sol_amount
                self.metrics['buy_count'] += 1
            else:
                self.metrics['sell_volume'] += sol_amount
                self.metrics['sell_count'] += 1
        
        # Update historical data
        if self.metrics['total_trades'] > 0:
            self.historical_data.append(self.metrics.copy())
            
            # Keep only the last 100 data points
            if len(self.historical_data) > 100:
                self.historical_data = self.historical_data[-100:]
        
        self.last_updated = current_time
    
    def analyze_trends(self, user_id: str) -> Dict[str, float]:
        """Analyze trading trends for a specific user"""
        user_trades = self.trade_history.get(user_id, [])
        if not user_trades:
            return {}
        
        current_time = time.time()
        trends = {}
        
        # Calculate trade frequency
        trade_timestamps = [t.timestamp for t in user_trades]
        trade_timestamps.sort()
        
        if len(trade_timestamps) > 1:
            intervals = [trade_timestamps[i+1] - trade_timestamps[i] 
                        for i in range(len(trade_timestamps)-1)]
            trends['avg_trade_interval'] = statistics.mean(intervals) if intervals else 0
            trends['trade_frequency'] = len(trade_timestamps) / (current_time - trade_timestamps[0]) * 86400  # trades/day
        
        # Calculate volume trends
        daily_volumes = defaultdict(float)
        for trade in user_trades:
            day = datetime.fromtimestamp(trade.timestamp).strftime('%Y-%m-%d')
            daily_volumes[day] += trade.sol_amount_float
        
        if len(daily_volumes) > 1:
            volumes = list(daily_volumes.values())
            trends['volume_trend'] = self._calculate_trend(volumes)
            trends['volume_volatility'] = statistics.stdev(volumes) / statistics.mean(volumes) if len(volumes) > 1 else 0
        
        # Calculate token diversity trend
        unique_tokens = set()
        token_diversity = []
        for trade in sorted(user_trades, key=lambda x: x.timestamp):
            unique_tokens.add(trade.symbol)
            token_diversity.append(len(unique_tokens))
        
        if len(token_diversity) > 1:
            trends['diversity_trend'] = self._calculate_trend(token_diversity)
        
        return trends
    
    def _calculate_trend(self, values: List[float], window: int = 5) -> float:
        """Calculate the trend of a time series using linear regression"""
        if len(values) < 2:
            return 0.0
            
        # Simple linear regression
        n = len(values)
        x = list(range(n))
        x_mean = sum(x) / n
        y_mean = sum(values) / n
        
        numerator = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return 0.0
            
        slope = numerator / denominator
        return slope * n  # Scale by number of points
    
    def calculate_advanced_metrics(self, user_id: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate advanced metrics for a user"""
        metrics = {}
        user_trades = self.trade_history.get(user_id, [])
        
        if not user_trades:
            return metrics
        
        # Calculate win rate (simplified - assumes selling at higher price is a win)
        token_prices = defaultdict(list)
        for trade in user_trades:
            if trade.sol_amount > 0 and trade.token_amount > 0:
                price = trade.sol_amount_float / (trade.token_amount / 1e9)  # Price per token in SOL
                token_prices[trade.mint].append((trade.timestamp, price, trade.is_buy))
        
        win_count = 0
        total_trades = 0
        
        for mint, trades in token_prices.items():
            trades.sort()  # Sort by timestamp
            buy_prices = [price for _, price, is_buy in trades if is_buy]
            sell_prices = [price for _, price, is_buy in trades if not is_buy]
            
            if buy_prices and sell_prices:
                avg_buy = sum(buy_prices) / len(buy_prices)
                avg_sell = sum(sell_prices) / len(sell_prices)
                
                if avg_sell > avg_buy * 1.01:  # 1% profit threshold
                    win_count += 1
                total_trades += 1
        
        if total_trades > 0:
            metrics['win_rate'] = win_count / total_trades
        
        # Calculate hold times
        hold_times = []
        positions = {}  # mint -> (buy_time, buy_price, amount)
        
        for trade in sorted(user_trades, key=lambda x: x.timestamp):
            if trade.is_buy:
                if trade.mint in positions:
                    # Already have a position, update average price
                    prev_time, prev_price, prev_amount = positions[trade.mint]
                    total_amount = prev_amount + (trade.token_amount / 1e9)  # Convert to token units
                    avg_price = ((prev_price * prev_amount) + 
                                (trade.sol_amount_float * (trade.token_amount / 1e9))) / total_amount
                    positions[trade.mint] = (trade.timestamp, avg_price, total_amount)
                else:
                    positions[trade.mint] = (
                        trade.timestamp,
                        trade.sol_amount_float / (trade.token_amount / 1e9) if trade.token_amount > 0 else 0,
                        trade.token_amount / 1e9
                    )
            else:
                if trade.mint in positions:
                    buy_time, buy_price, amount = positions[trade.mint]
                    if amount > 0:
                        hold_time = trade.timestamp - buy_time
                        hold_times.append(hold_time / 3600)  # Convert to hours
                        # Update position
                        sold_amount = min(amount, trade.token_amount / 1e9)
                        remaining = amount - sold_amount
                        if remaining > 1e-9:  # Account for floating point errors
                            positions[trade.mint] = (trade.timestamp, buy_price, remaining)
                        else:
                            del positions[trade.mint]
        
        if hold_times:
            metrics['avg_hold_time_hours'] = statistics.mean(hold_times)
            metrics['median_hold_time_hours'] = statistics.median(hold_times)
        
        # Add trend analysis
        trends = self.analyze_trends(user_id)
        metrics.update(trends)
        
        return metrics
    
    def identify_top_traders(self, limit: int = 10, min_trades: int = 1, min_volume: float = 0) -> List[Dict[str, Any]]:
        """Identify potential KOLs based on trading activity"""
        print("Fetching recent trades...")
        trades = self.api.get_latest_trades(limit=100)  # Get more trades for better analysis
        
        if not trades:
            print("No trades found. The API might be down or the response format has changed.")
            return []
        
        print(f"\nReceived {len(trades) if isinstance(trades, (list, dict)) else 1} trade(s)")
        
        # Print the full response for debugging
        print("\nSample trade structure:")
        if trades and len(trades) > 0:
            print(json.dumps(trades[0].to_dict(), indent=2))
        else:
            print("{}")
        
        # If we got a single trade instead of a list, convert it to a list
        if isinstance(trades, dict):
            trades = [trades]
            
        if not isinstance(trades, list):
            print(f"Unexpected trades format: {type(trades)}")
            return []
            
        if not trades:
            print("No trades found in the response.")
            return []
        
        # Update metrics with new trades
        self.update_metrics(trades)
        
        # Aggregate trade data by user
        user_activity: Dict[str, Dict[str, Any]] = {}
        
        for trade in trades:
            user_id = trade.user
            
            if not user_id:
                print(f"Skipping trade with missing user ID: {trade.signature}")
                continue
                
            if user_id not in user_activity:
                user_activity[user_id] = {
                    'trades': 0,
                    'volume': 0.0,
                    'buy_volume': 0.0,
                    'sell_volume': 0.0,
                    'last_trade': 0,
                    'address': user_id,
                    'details': [],
                    'symbols': set(),  # Track unique tokens traded
                    'buy_count': 0,    # Track number of buy trades
                    'sell_count': 0,   # Track number of sell trades
                    'first_seen': trade.timestamp,
                    'last_seen': 0,
                    'profitability': 0.0,
                    'consistency': 0.0,
                    'risk_score': 0.0,
                    'advanced_metrics': {}
                }
            
            # Update user activity
            user_data = user_activity[user_id]
            user_data['trades'] += 1
            
            # Convert from lamports to SOL (1 SOL = 1,000,000,000 lamports)
            sol_amount = trade.sol_amount_float
            token_amount = trade.token_amount
            symbol = trade.symbol
            is_buy = trade.is_buy
            
            user_data['volume'] += sol_amount
            user_data['last_seen'] = max(user_data['last_seen'], trade.timestamp)
            
            if is_buy:
                user_data['buy_volume'] += sol_amount
                user_data['buy_count'] += 1
            else:
                user_data['sell_volume'] += sol_amount
                user_data['sell_count'] += 1
            
            # Track unique symbols
            if symbol != 'UNKNOWN':
                user_data['symbols'].add(symbol)
            
            # Store trade details
            user_data['details'].append({
                'timestamp': trade.timestamp,
                'symbol': symbol,
                'is_buy': is_buy,
                'sol_amount': sol_amount,
                'token_amount': token_amount,
                'mint': trade.mint,
                'signature': trade.signature
            })
        
        # Filter and sort users
        filtered_users = [
            user for user in user_activity.values() 
            if user['trades'] >= min_trades and user['volume'] >= min_volume
        ]
                # Calculate score for each user
        for user_data in filtered_users:
            user_id = user_data['address']
            
            # Calculate base metrics
            trade_count = user_data['trades']
            volume = user_data['volume']
            unique_symbols = len(user_data['symbols'])
            
            # Base score components (normalized)
            trade_score = min(trade_count / 10, 1.0)  # Cap at 10 trades
            volume_score = min(volume / 100, 1.0)     # Cap at 100 SOL
            diversity_score = min(unique_symbols / 5, 1.0)  # Cap at 5 unique symbols
            
            # Balance between buy and sell activity
            if trade_count > 0:
                buy_ratio = user_data['buy_count'] / trade_count
                # Slight preference for balanced traders (not just buyers or just sellers)
                balance_score = 1.0 - abs(0.5 - buy_ratio) * 2  # 1.0 for 50/50, 0.0 for all buys or all sells
            else:
                balance_score = 0.5
            
            # Calculate trend analysis
            trend_metrics = self.analyze_trends(user_id)
            trend_score = 0.0
            
            if trend_metrics:
                # Calculate trend score (weighted average of different trend metrics)
                trend_score = (
                    (trend_metrics.get('trade_frequency_trend', 0.0) * 0.4) +
                    (trend_metrics.get('volume_trend', 0.0) * 0.4) +
                    (trend_metrics.get('diversity_trend', 0.0) * 0.2)
                )
                # Normalize to 0-1 range
                trend_score = max(0.0, min(1.0, (trend_score + 1) / 2))  # Convert from -1..1 to 0..1
                
                # Store trend metrics for display
                user_data['trend_metrics'] = trend_metrics
            
            # Calculate final score (weighted average)
            user_data['score'] = (
                (trade_score * TRADE_ACTIVITY_WEIGHT) +
                (volume_score * VOLUME_WEIGHT) +
                (diversity_score * DIVERSITY_WEIGHT) +
                (balance_score * BALANCE_WEIGHT) +
                (trend_score * TREND_WEIGHT)
            )
            
            # Calculate advanced metrics
            self.calculate_advanced_metrics(user_id, user_data)
        
        # Sort by score (descending) and limit results
        sorted_traders = sorted(
            filtered_users,
            key=lambda x: x['score'],
            reverse=True
        )[:limit]
        
        # Add rank to each trader
        for i, trader in enumerate(sorted_traders, 1):
            trader['rank'] = i
        
        return sorted_traders


def format_duration(seconds: float) -> str:
    """Format duration in seconds to a human-readable string"""
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        return f"{seconds // 60}m {seconds % 60}s"
    elif seconds < 86400:
        return f"{seconds // 3600}h {(seconds % 3600) // 60}m"
    else:
        return f"{seconds // 86400}d {(seconds % 86400) // 3600}h"

def format_number(value: float, decimals: int = 2) -> str:
    """Format a number with appropriate units"""
    if value >= 1_000_000_000:
        return f"{value/1_000_000_000:.{decimals}}B"
    elif value >= 1_000_000:
        return f"{value/1_000_000:.{decimals}}M"
    elif value >= 1_000:
        return f"{value/1_000:.{decimals}}K"
    else:
        return f"{value:.{decimals}}"

def print_trader_details(trader: Dict[str, Any], rank: int):
    """Print detailed information about a trader"""
    # Basic info
    print(f"\n{'='*80}")
    print(f"#{rank}. {trader['address']} (Score: {trader['score']:.2f})")
    print(f"{'='*80}")
    
    # Trading stats
    print("\n📊 Trading Statistics:")
    print(f"   • Trades: {trader['trades']:,} (Buys: {trader['buy_count']:,}, Sells: {trader['sell_count']:,})")
    print(f"   • Total Volume: {trader['volume']:,.2f} SOL (Buy: {trader['buy_volume']:,.2f}, Sell: {trader['sell_volume']:,.2f} SOL)")
    print(f"   • Unique Tokens: {len(trader['symbols']):,}")
    
    # Time-based metrics
    if 'first_seen' in trader and 'last_seen' in trader:
        duration = trader['last_seen'] - trader['first_seen']
        print(f"   • Active Period: {format_duration(duration)}")
        if trader['trades'] > 1:
            trades_per_day = trader['trades'] / (duration / 86400)  # 86400 seconds in a day
            print(f"   • Trades/Day: {trades_per_day:.1f}")
    
    # Advanced metrics
    metrics = trader.get('advanced_metrics', {})
    if metrics:
        print("\n📈 Advanced Metrics:")
        
        if 'win_rate' in metrics:
            print(f"   • Win Rate: {metrics['win_rate']*100:.1f}%")
            
        if 'avg_hold_time_hours' in metrics:
            print(f"   • Avg Hold Time: {metrics['avg_hold_time_hours']:.1f} hours")
            
        if 'volume_trend' in metrics:
            trend = metrics['volume_trend']
            trend_str = "▲ Increasing" if trend > 0.1 else "▼ Decreasing" if trend < -0.1 else "➔ Stable"
            print(f"   • Volume Trend: {trend_str} ({trend:+.2f})")
            
        if 'trade_frequency' in metrics:
            print(f"   • Trade Frequency: {metrics['trade_frequency']:.1f} trades/day")
    
    # Recent trades
    print("\n💱 Recent Trades:")
    for trade in sorted(trader['details'], key=lambda x: x['timestamp'], reverse=True)[:5]:
        trade_type = "🟢 BUY " if trade['is_buy'] else "🔴 SELL"
        time_str = datetime.fromtimestamp(trade['timestamp']).strftime('%Y-%m-%d %H:%M')
        sol_amount = trade['sol_amount']
        token_amount = trade['token_amount']
        
        # Calculate price per token in SOL
        price_per_token = sol_amount / (token_amount / 1e9) if token_amount > 0 else 0
        
        print(f"   • [{time_str}] {trade_type} {format_number(token_amount)} {trade['symbol']} "
            f"for {sol_amount:.4f} SOL ({price_per_token:.2e} SOL/token)")
    
    # Top tokens
    if trader['symbols']:
        print("\n🏷️  Top Tokens Traded:")
        tokens = sorted(trader['symbols'])
        print("   • " + ", ".join(tokens[:10]) + ("..." if len(tokens) > 10 else ""))
    
    print("\n" + "-"*40 + "\n")

def main():
    print("🔍 === Pump.fun KOL Tracker === 🔍")
    print("Analyzing trading activity to identify potential KOLs...\n")
    
    # Initialize the API client
    api = PumpFunAPI()
    tracker = KOLTracker(api)
    
    try:
        # Get top traders with lower thresholds for testing
        print("Fetching and analyzing trade data...")
        top_traders = tracker.identify_top_traders(
            limit=10,          # Show top 10 traders
            min_trades=1,      # Minimum 1 trade to be included
            min_volume=0.1     # Minimum 0.1 SOL volume
        )
        
        if not top_traders:
            print("\n❌ No traders found matching the criteria.")
            return
        
        # Print summary
        print(f"\n🎯 Found {len(top_traders)} active traders\n")
        
        # Print leaderboard
        print("🏆 Leaderboard:")
        print("Rank  Address" + " "*30 + "Score  Trades  Volume (SOL)")
        print("-" * 70)
        
        for i, trader in enumerate(top_traders, 1):
            addr_short = f"{trader['address'][:6]}...{trader['address'][-4:]}"
            print(f"{i:2d}.   {addr_short:35} {trader['score']:.2f}  {trader['trades']:6d}  {trader['volume']:8.2f}")
        
        # Show detailed view for top 3 traders
        print("\n" + "="*80)
        print(f"📊 Detailed Analysis for Top {min(3, len(top_traders))} Traders")
        print("="*80)
        
        for i, trader in enumerate(top_traders[:3], 1):
            print_trader_details(trader, i)
        
        print("\n✅ Analysis complete!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ An error occurred: {e}")
        if hasattr(e, '__traceback__'):
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
