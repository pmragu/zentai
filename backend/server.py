from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
import httpx
import asyncio
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging
from contextlib import asynccontextmanager

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables for caching
stock_cache = {}
cache_timestamp = None
CACHE_DURATION = 300  # 5 minutes cache

# S&P 500 mock data for MVP (we'll enhance this later)
SP500_STOCKS = [
    {"symbol": "AAPL", "name": "Apple Inc.", "sector": "Technology", "market_cap": 2850000000000},
    {"symbol": "MSFT", "name": "Microsoft Corp", "sector": "Technology", "market_cap": 2400000000000},
    {"symbol": "GOOGL", "name": "Alphabet Inc", "sector": "Technology", "market_cap": 1650000000000},
    {"symbol": "AMZN", "name": "Amazon.com Inc", "sector": "Consumer Discretionary", "market_cap": 1500000000000},
    {"symbol": "NVDA", "name": "NVIDIA Corp", "sector": "Technology", "market_cap": 1200000000000},
    {"symbol": "TSLA", "name": "Tesla Inc", "sector": "Consumer Discretionary", "market_cap": 800000000000},
    {"symbol": "META", "name": "Meta Platforms", "sector": "Technology", "market_cap": 750000000000},
    {"symbol": "JPM", "name": "JPMorgan Chase", "sector": "Financial", "market_cap": 450000000000},
    {"symbol": "V", "name": "Visa Inc", "sector": "Financial", "market_cap": 400000000000},
    {"symbol": "JNJ", "name": "Johnson & Johnson", "sector": "Healthcare", "market_cap": 380000000000},
    {"symbol": "WMT", "name": "Walmart Inc", "sector": "Consumer Staples", "market_cap": 370000000000},
    {"symbol": "PG", "name": "Procter & Gamble", "sector": "Consumer Staples", "market_cap": 350000000000},
    {"symbol": "UNH", "name": "UnitedHealth Group", "sector": "Healthcare", "market_cap": 340000000000},
    {"symbol": "HD", "name": "Home Depot", "sector": "Consumer Discretionary", "market_cap": 320000000000},
    {"symbol": "MA", "name": "Mastercard Inc", "sector": "Financial", "market_cap": 310000000000},
    {"symbol": "BAC", "name": "Bank of America", "sector": "Financial", "market_cap": 280000000000},
    {"symbol": "XOM", "name": "Exxon Mobil Corp", "sector": "Energy", "market_cap": 270000000000},
    {"symbol": "ABBV", "name": "AbbVie Inc", "sector": "Healthcare", "market_cap": 260000000000},
    {"symbol": "KO", "name": "Coca-Cola Co", "sector": "Consumer Staples", "market_cap": 250000000000},
    {"symbol": "CVX", "name": "Chevron Corp", "sector": "Energy", "market_cap": 240000000000},
    {"symbol": "LLY", "name": "Eli Lilly", "sector": "Healthcare", "market_cap": 230000000000},
    {"symbol": "AVGO", "name": "Broadcom Inc", "sector": "Technology", "market_cap": 220000000000},
    {"symbol": "PEP", "name": "PepsiCo Inc", "sector": "Consumer Staples", "market_cap": 210000000000},
    {"symbol": "TMO", "name": "Thermo Fisher", "sector": "Healthcare", "market_cap": 200000000000},
    {"symbol": "COST", "name": "Costco Wholesale", "sector": "Consumer Staples", "market_cap": 190000000000}
]

class StockData(BaseModel):
    symbol: str
    name: str
    price: float
    change: float
    change_percent: float
    volume: int
    market_cap: int
    sector: str
    last_updated: str

# Database connection
mongo_client = None
database = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global mongo_client, database
    mongo_url = os.getenv('MONGO_URL', 'mongodb://localhost:27017')
    mongo_client = AsyncIOMotorClient(mongo_url)
    database = mongo_client.financedb
    logger.info("Connected to MongoDB")
    yield
    # Shutdown
    if mongo_client:
        mongo_client.close()
        logger.info("Disconnected from MongoDB")

# Initialize FastAPI app
app = FastAPI(title="FinanceHeat API", lifespan=lifespan)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def get_alpha_vantage_data(symbol: str) -> Dict:
    """Fetch real-time stock data from Alpha Vantage API"""
    api_key = os.getenv('ALPHA_VANTAGE_KEY', 'SCVSCSI92LWOY17P')
    
    url = f"https://www.alphavantage.co/query"
    params = {
        "function": "GLOBAL_QUOTE",
        "symbol": symbol,
        "apikey": api_key
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            data = response.json()
            
            if "Global Quote" in data:
                quote = data["Global Quote"]
                return {
                    "symbol": quote.get("01. symbol", symbol),
                    "price": float(quote.get("05. price", 0)),
                    "change": float(quote.get("09. change", 0)),
                    "change_percent": float(quote.get("10. change percent", "0%").replace("%", "")),
                    "volume": int(quote.get("06. volume", 0)),
                    "last_updated": quote.get("07. latest trading day", "")
                }
            else:
                logger.warning(f"No data for {symbol}: {data}")
                return None
    except Exception as e:
        logger.error(f"Error fetching data for {symbol}: {e}")
        return None

async def generate_mock_data() -> List[StockData]:
    """Generate realistic mock data for demonstration"""
    import random
    
    stocks = []
    for stock_info in SP500_STOCKS:
        # Generate realistic price changes
        base_price = random.uniform(50, 500)
        change_percent = random.uniform(-8, 8)
        change_dollar = base_price * (change_percent / 100)
        
        stock = StockData(
            symbol=stock_info["symbol"],
            name=stock_info["name"],
            price=round(base_price, 2),
            change=round(change_dollar, 2),
            change_percent=round(change_percent, 2),
            volume=random.randint(1000000, 50000000),
            market_cap=stock_info["market_cap"],
            sector=stock_info["sector"],
            last_updated=datetime.now().isoformat()
        )
        stocks.append(stock)
    
    return stocks

async def get_cached_or_fresh_data() -> List[StockData]:
    """Get cached data or fetch fresh data if cache is expired"""
    global stock_cache, cache_timestamp
    
    now = datetime.now()
    
    # Check if cache is valid (5 minutes)
    if cache_timestamp and (now - cache_timestamp).seconds < CACHE_DURATION:
        logger.info("Returning cached data")
        return [StockData(**stock) for stock in stock_cache]
    
    logger.info("Cache expired or empty, fetching fresh data")
    
    # For MVP, we'll use mock data. In production, we'd fetch real data
    # with rate limiting for Alpha Vantage API
    stocks = await generate_mock_data()
    
    # Update cache
    stock_cache = [stock.dict() for stock in stocks]
    cache_timestamp = now
    
    return stocks

@app.get("/")
async def root():
    return {"message": "FinanceHeat API - Real-time Stock Market Heatmap"}

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/stocks", response_model=List[StockData])
async def get_all_stocks():
    """Get all stock data for heatmap"""
    try:
        stocks = await get_cached_or_fresh_data()
        return stocks
    except Exception as e:
        logger.error(f"Error getting stocks: {e}")
        raise HTTPException(status_code=500, detail="Error fetching stock data")

@app.get("/api/stocks/{symbol}", response_model=StockData)
async def get_stock(symbol: str):
    """Get specific stock data"""
    try:
        stocks = await get_cached_or_fresh_data()
        for stock in stocks:
            if stock.symbol.upper() == symbol.upper():
                return stock
        raise HTTPException(status_code=404, detail=f"Stock {symbol} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting stock {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Error fetching stock data")

@app.get("/api/stocks/sector/{sector}")
async def get_stocks_by_sector(sector: str):
    """Get stocks filtered by sector"""
    try:
        stocks = await get_cached_or_fresh_data()
        filtered_stocks = [stock for stock in stocks if stock.sector.lower() == sector.lower()]
        return filtered_stocks
    except Exception as e:
        logger.error(f"Error getting stocks by sector {sector}: {e}")
        raise HTTPException(status_code=500, detail="Error fetching sector data")

@app.get("/api/market-status")
async def get_market_status():
    """Get current market status"""
    now = datetime.now()
    # Simple market hours check (9:30 AM - 4:00 PM EST on weekdays)
    is_weekend = now.weekday() >= 5
    current_hour = now.hour
    
    if is_weekend:
        status = "CLOSED"
        message = "Market closed - Weekend"
    elif 9 <= current_hour < 16:  # Simplified market hours
        status = "OPEN"
        message = "Market open - Live data"
    else:
        status = "CLOSED"
        message = "Market closed - After hours"
    
    return {
        "status": status,
        "message": message,
        "last_updated": now.isoformat(),
        "next_open": "Monday 9:30 AM EST" if is_weekend else "Next business day"
    }

# Background task to refresh data periodically
async def refresh_data_periodically():
    """Background task to refresh stock data"""
    while True:
        try:
            await asyncio.sleep(60)  # Wait 1 minute
            await get_cached_or_fresh_data()
            logger.info("Background data refresh completed")
        except Exception as e:
            logger.error(f"Error in background refresh: {e}")

# Start background task
@app.on_event("startup")
async def startup_event():
    asyncio.create_task(refresh_data_periodically())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)