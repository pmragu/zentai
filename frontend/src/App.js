import React, { useState, useEffect, useCallback } from 'react';
import { Search, Filter, Settings, TrendingUp, TrendingDown, Activity, Clock, Wifi, WifiOff } from 'lucide-react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [stocks, setStocks] = useState([]);
  const [filteredStocks, setFilteredStocks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedSector, setSelectedSector] = useState('all');
  const [selectedStock, setSelectedStock] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [isConnected, setIsConnected] = useState(true);
  const [marketStatus, setMarketStatus] = useState({ status: 'LOADING', message: 'Loading...' });

  // Fetch stock data
  const fetchStocks = useCallback(async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/stocks`);
      if (!response.ok) throw new Error('Failed to fetch stocks');
      
      const data = await response.json();
      setStocks(data);
      setFilteredStocks(data);
      setLastUpdated(new Date());
      setIsConnected(true);
      setError(null);
    } catch (err) {
      console.error('Error fetching stocks:', err);
      setError(err.message);
      setIsConnected(false);
    } finally {
      setLoading(false);
    }
  }, []);

  // Fetch market status
  const fetchMarketStatus = useCallback(async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/market-status`);
      if (!response.ok) throw new Error('Failed to fetch market status');
      
      const data = await response.json();
      setMarketStatus(data);
    } catch (err) {
      console.error('Error fetching market status:', err);
    }
  }, []);

  // Initial data fetch
  useEffect(() => {
    fetchStocks();
    fetchMarketStatus();
  }, [fetchStocks, fetchMarketStatus]);

  // Auto-refresh data every 30 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      if (marketStatus.status === 'OPEN') {
        fetchStocks();
      }
    }, 30000);

    return () => clearInterval(interval);
  }, [fetchStocks, marketStatus.status]);

  // Filter stocks based on search and sector
  useEffect(() => {
    let filtered = stocks;

    if (searchTerm) {
      filtered = filtered.filter(stock => 
        stock.symbol.toLowerCase().includes(searchTerm.toLowerCase()) ||
        stock.name.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    if (selectedSector !== 'all') {
      filtered = filtered.filter(stock => 
        stock.sector.toLowerCase() === selectedSector.toLowerCase()
      );
    }

    setFilteredStocks(filtered);
  }, [stocks, searchTerm, selectedSector]);

  // Get unique sectors
  const sectors = ['all', ...new Set(stocks.map(stock => stock.sector))];

  // Color calculation based on percentage change
  const getStockColor = (changePercent) => {
    if (changePercent === 0) return 'bg-gray-500';
    
    const intensity = Math.min(Math.abs(changePercent) / 5, 1); // Max intensity at 5%
    
    if (changePercent > 0) {
      // Green shades for positive
      if (intensity > 0.8) return 'bg-green-600';
      if (intensity > 0.6) return 'bg-green-500';
      if (intensity > 0.4) return 'bg-green-400';
      if (intensity > 0.2) return 'bg-green-300';
      return 'bg-green-200';
    } else {
      // Red shades for negative
      if (intensity > 0.8) return 'bg-red-600';
      if (intensity > 0.6) return 'bg-red-500';
      if (intensity > 0.4) return 'bg-red-400';
      if (intensity > 0.2) return 'bg-red-300';
      return 'bg-red-200';
    }
  };

  // Size calculation based on market cap
  const getStockSize = (marketCap) => {
    if (marketCap > 1000000000000) return 'w-32 h-24'; // > 1T
    if (marketCap > 500000000000) return 'w-28 h-20';  // > 500B
    if (marketCap > 100000000000) return 'w-24 h-16';  // > 100B
    if (marketCap > 50000000000) return 'w-20 h-12';   // > 50B
    return 'w-16 h-10'; // Default
  };

  // Format market cap
  const formatMarketCap = (marketCap) => {
    if (marketCap >= 1000000000000) return `$${(marketCap / 1000000000000).toFixed(1)}T`;
    if (marketCap >= 1000000000) return `$${(marketCap / 1000000000).toFixed(1)}B`;
    if (marketCap >= 1000000) return `$${(marketCap / 1000000).toFixed(1)}M`;
    return `$${marketCap}`;
  };

  // Format volume
  const formatVolume = (volume) => {
    if (volume >= 1000000) return `${(volume / 1000000).toFixed(1)}M`;
    if (volume >= 1000) return `${(volume / 1000).toFixed(1)}K`;
    return volume.toString();
  };

  if (loading) {
    return (
      <div className="app">
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <h2>Loading FinanceHeat...</h2>
          <p>Fetching real-time market data</p>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-content">
          <div className="header-left">
            <h1 className="app-title">
              <TrendingUp className="app-icon" />
              FinanceHeat
            </h1>
            <div className="market-status">
              <div className={`status-indicator ${marketStatus.status === 'OPEN' ? 'status-open' : 'status-closed'}`}></div>
              <span className="status-text">{marketStatus.message}</span>
            </div>
          </div>
          
          <div className="header-right">
            <div className="connection-status">
              {isConnected ? (
                <Wifi className="connection-icon connected" />
              ) : (
                <WifiOff className="connection-icon disconnected" />
              )}
            </div>
            {lastUpdated && (
              <div className="last-updated">
                <Clock size={16} />
                <span>Updated {lastUpdated.toLocaleTimeString()}</span>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Controls */}
      <div className="controls">
        <div className="search-container">
          <Search className="search-icon" />
          <input
            type="text"
            placeholder="Search stocks..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="search-input"
          />
        </div>

        <div className="filter-container">
          <Filter className="filter-icon" />
          <select
            value={selectedSector}
            onChange={(e) => setSelectedSector(e.target.value)}
            className="sector-select"
          >
            {sectors.map(sector => (
              <option key={sector} value={sector}>
                {sector === 'all' ? 'All Sectors' : sector}
              </option>
            ))}
          </select>
        </div>

        <div className="stats">
          <div className="stat">
            <span className="stat-label">Stocks:</span>
            <span className="stat-value">{filteredStocks.length}</span>
          </div>
          <div className="stat">
            <span className="stat-label">Gainers:</span>
            <span className="stat-value text-green-600">
              {filteredStocks.filter(s => s.change_percent > 0).length}
            </span>
          </div>
          <div className="stat">
            <span className="stat-label">Losers:</span>
            <span className="stat-value text-red-600">
              {filteredStocks.filter(s => s.change_percent < 0).length}
            </span>
          </div>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="error-banner">
          <p>⚠️ {error}</p>
          <button onClick={fetchStocks} className="retry-button">
            Retry
          </button>
        </div>
      )}

      {/* Heatmap */}
      <main className="heatmap-container">
        <div className="heatmap">
          {filteredStocks.map((stock) => (
            <div
              key={stock.symbol}
              className={`stock-tile ${getStockColor(stock.change_percent)} ${getStockSize(stock.market_cap)}`}
              onClick={() => setSelectedStock(stock)}
            >
              <div className="stock-symbol">{stock.symbol}</div>
              <div className="stock-change">
                {stock.change_percent > 0 ? '+' : ''}{stock.change_percent.toFixed(2)}%
              </div>
              <div className="stock-price">${stock.price.toFixed(2)}</div>
            </div>
          ))}
        </div>

        {filteredStocks.length === 0 && !loading && (
          <div className="no-results">
            <Activity size={48} />
            <h3>No stocks found</h3>
            <p>Try adjusting your search or filter criteria</p>
          </div>
        )}
      </main>

      {/* Stock Detail Modal */}
      {selectedStock && (
        <div className="modal-overlay" onClick={() => setSelectedStock(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <h2>{selectedStock.symbol}</h2>
                <p className="company-name">{selectedStock.name}</p>
              </div>
              <button
                className="close-button"
                onClick={() => setSelectedStock(null)}
              >
                ×
              </button>
            </div>

            <div className="modal-body">
              <div className="price-section">
                <div className="current-price">
                  ${selectedStock.price.toFixed(2)}
                </div>
                <div className={`price-change ${selectedStock.change_percent >= 0 ? 'positive' : 'negative'}`}>
                  {selectedStock.change_percent >= 0 ? (
                    <TrendingUp size={16} />
                  ) : (
                    <TrendingDown size={16} />
                  )}
                  {selectedStock.change >= 0 ? '+' : ''}${selectedStock.change.toFixed(2)} 
                  ({selectedStock.change_percent >= 0 ? '+' : ''}{selectedStock.change_percent.toFixed(2)}%)
                </div>
              </div>

              <div className="stock-details">
                <div className="detail-row">
                  <span className="detail-label">Market Cap:</span>
                  <span className="detail-value">{formatMarketCap(selectedStock.market_cap)}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Volume:</span>
                  <span className="detail-value">{formatVolume(selectedStock.volume)}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Sector:</span>
                  <span className="detail-value">{selectedStock.sector}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Last Updated:</span>
                  <span className="detail-value">
                    {new Date(selectedStock.last_updated).toLocaleString()}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Legend */}
      <div className="legend">
        <h3>Legend</h3>
        <div className="legend-items">
          <div className="legend-item">
            <div className="legend-color bg-green-500"></div>
            <span>Positive Change</span>
          </div>
          <div className="legend-item">
            <div className="legend-color bg-red-500"></div>
            <span>Negative Change</span>
          </div>
          <div className="legend-item">
            <div className="legend-color bg-gray-500"></div>
            <span>No Change</span>
          </div>
        </div>
        <p className="legend-note">
          Size represents market capitalization • Color intensity shows price change magnitude
        </p>
      </div>
    </div>
  );
}

export default App;