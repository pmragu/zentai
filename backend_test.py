import requests
import sys
from datetime import datetime
import json

class FinanceHeatAPITester:
    def __init__(self, base_url="https://8f7d8152-46f1-4dcc-a272-909cd9c2090f.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def run_test(self, name, method, endpoint, expected_status, expected_fields=None, test_data_validation=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=test_data_validation, headers=headers, timeout=10)

            success = response.status_code == expected_status
            
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                
                # Validate response structure if expected_fields provided
                if expected_fields:
                    try:
                        response_data = response.json()
                        if isinstance(response_data, list) and len(response_data) > 0:
                            # Check first item in list
                            self.validate_fields(response_data[0], expected_fields, name)
                        elif isinstance(response_data, dict):
                            # Check dict directly
                            self.validate_fields(response_data, expected_fields, name)
                    except Exception as e:
                        print(f"⚠️  Response validation error: {e}")
                
                return True, response.json() if response.content else {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                if response.content:
                    print(f"   Response: {response.text[:200]}...")
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timeout")
            return False, {}
        except requests.exceptions.ConnectionError:
            print(f"❌ Failed - Connection error")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def validate_fields(self, data, expected_fields, test_name):
        """Validate that response contains expected fields"""
        missing_fields = []
        for field in expected_fields:
            if field not in data:
                missing_fields.append(field)
        
        if missing_fields:
            print(f"⚠️  Missing fields in {test_name}: {missing_fields}")
        else:
            print(f"✅ All expected fields present in {test_name}")

    def test_health_endpoint(self):
        """Test health check endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "api/health",
            200,
            expected_fields=["status", "timestamp"]
        )
        return success

    def test_market_status(self):
        """Test market status endpoint"""
        success, response = self.run_test(
            "Market Status",
            "GET",
            "api/market-status",
            200,
            expected_fields=["status", "message", "last_updated", "next_open"]
        )
        if success and response:
            print(f"   Market Status: {response.get('status')} - {response.get('message')}")
        return success

    def test_all_stocks(self):
        """Test getting all stocks"""
        success, response = self.run_test(
            "Get All Stocks",
            "GET",
            "api/stocks",
            200,
            expected_fields=["symbol", "name", "price", "change", "change_percent", "volume", "market_cap", "sector", "last_updated"]
        )
        
        if success and response:
            print(f"   Retrieved {len(response)} stocks")
            if len(response) > 0:
                # Check some data quality
                stock = response[0]
                print(f"   Sample stock: {stock.get('symbol')} - ${stock.get('price')} ({stock.get('change_percent')}%)")
                
                # Validate we have the expected 25 stocks
                if len(response) == 25:
                    print("✅ Correct number of stocks (25)")
                else:
                    print(f"⚠️  Expected 25 stocks, got {len(response)}")
                    
                # Check for major stocks
                symbols = [s.get('symbol') for s in response]
                major_stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA']
                missing_major = [s for s in major_stocks if s not in symbols]
                if not missing_major:
                    print("✅ All major stocks present")
                else:
                    print(f"⚠️  Missing major stocks: {missing_major}")
        
        return success, response

    def test_individual_stock(self, symbol):
        """Test getting individual stock data"""
        success, response = self.run_test(
            f"Get Stock {symbol}",
            "GET",
            f"api/stocks/{symbol}",
            200,
            expected_fields=["symbol", "name", "price", "change", "change_percent", "volume", "market_cap", "sector", "last_updated"]
        )
        
        if success and response:
            print(f"   Stock: {response.get('name')} ({response.get('symbol')})")
            print(f"   Price: ${response.get('price')} | Change: {response.get('change_percent')}%")
            print(f"   Sector: {response.get('sector')} | Market Cap: ${response.get('market_cap'):,}")
        
        return success

    def test_invalid_stock(self):
        """Test getting non-existent stock"""
        success, response = self.run_test(
            "Get Invalid Stock",
            "GET",
            "api/stocks/INVALID",
            404
        )
        return success

    def test_stocks_by_sector(self, sector):
        """Test getting stocks by sector"""
        success, response = self.run_test(
            f"Get Stocks by Sector: {sector}",
            "GET",
            f"api/stocks/sector/{sector}",
            200
        )
        
        if success and response:
            print(f"   Found {len(response)} stocks in {sector} sector")
            if len(response) > 0:
                # Verify all stocks are from the correct sector
                wrong_sector = [s for s in response if s.get('sector', '').lower() != sector.lower()]
                if not wrong_sector:
                    print(f"✅ All stocks belong to {sector} sector")
                else:
                    print(f"⚠️  Found {len(wrong_sector)} stocks from wrong sector")
        
        return success

    def test_performance_and_caching(self):
        """Test API performance and caching"""
        print(f"\n🔍 Testing Performance and Caching...")
        
        # First request
        start_time = datetime.now()
        success1, _ = self.run_test("Performance Test 1", "GET", "api/stocks", 200)
        first_duration = (datetime.now() - start_time).total_seconds()
        
        # Second request (should be cached)
        start_time = datetime.now()
        success2, _ = self.run_test("Performance Test 2", "GET", "api/stocks", 200)
        second_duration = (datetime.now() - start_time).total_seconds()
        
        print(f"   First request: {first_duration:.2f}s")
        print(f"   Second request: {second_duration:.2f}s")
        
        if second_duration < first_duration:
            print("✅ Caching appears to be working (second request faster)")
        else:
            print("⚠️  Caching may not be working optimally")
        
        return success1 and success2

def main():
    print("🚀 Starting FinanceHeat API Testing...")
    print("=" * 60)
    
    tester = FinanceHeatAPITester()
    
    # Test basic endpoints
    tester.test_health_endpoint()
    tester.test_market_status()
    
    # Test stock endpoints
    stocks_success, all_stocks = tester.test_all_stocks()
    
    # Test individual stocks
    test_symbols = ['AAPL', 'MSFT', 'GOOGL']
    for symbol in test_symbols:
        tester.test_individual_stock(symbol)
    
    # Test invalid stock
    tester.test_invalid_stock()
    
    # Test sector filtering
    test_sectors = ['Technology', 'Healthcare', 'Financial']
    for sector in test_sectors:
        tester.test_stocks_by_sector(sector)
    
    # Test performance
    tester.test_performance_and_caching()
    
    # Print final results
    print("\n" + "=" * 60)
    print("📊 FINAL TEST RESULTS")
    print("=" * 60)
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 ALL TESTS PASSED!")
        return 0
    else:
        print(f"❌ {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())