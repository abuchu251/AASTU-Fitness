# Load Testing

## Overview

Load testing validates system performance under expected and peak loads.

## Tools

### Recommended: Locust

Locust is a Python-based load testing tool that's easy to use and configure.

### Installation

```bash
pip install locust
```

## Quick Start

### Basic Load Test

```bash
# Run load test
locust -f tests/load/basic_load_test.py --host=http://localhost:8010

# Open browser: http://localhost:8089
# Set users and spawn rate
# Start test
```

### Example Test File

See `tests/load/basic_load_test.py` for example.

## Test Scenarios

### 1. Workout Submission Load Test
- Test workout submission endpoint
- Vary user count (10, 50, 100, 500)
- Measure response times
- Check error rates

### 2. Authentication Load Test
- Test login endpoint
- Test registration endpoint
- Measure token generation time

### 3. Leaderboard Load Test
- Test leaderboard retrieval
- Test with different query parameters
- Measure response times

## Running Tests

```bash
# Basic test
locust -f tests/load/basic_load_test.py

# With specific host
locust -f tests/load/basic_load_test.py --host=http://localhost:8010

# Headless mode (no UI)
locust -f tests/load/basic_load_test.py --headless -u 100 -r 10 -t 5m

# Distributed mode
locust -f tests/load/basic_load_test.py --master
locust -f tests/load/basic_load_test.py --worker --master-host=localhost
```

## Metrics to Monitor

1. **Response Times**
   - Average
   - Median (p50)
   - 95th percentile (p95)
   - 99th percentile (p99)

2. **Throughput**
   - Requests per second
   - Successful requests
   - Failed requests

3. **Error Rates**
   - HTTP 4xx errors
   - HTTP 5xx errors
   - Timeout errors

4. **Resource Usage**
   - CPU usage
   - Memory usage
   - Database connections
   - RabbitMQ queue depths

## Best Practices

1. **Start Small**: Begin with low user count
2. **Gradual Increase**: Ramp up users gradually
3. **Monitor Resources**: Watch CPU, memory, database
4. **Test Realistic Scenarios**: Use realistic data
5. **Run Multiple Times**: Average results over multiple runs
6. **Document Results**: Save test results for comparison

## Alternative Tools

- **k6**: JavaScript-based, good for CI/CD
- **Apache JMeter**: Java-based, feature-rich
- **Artillery**: Node.js-based, easy to use

## Resources

- [Locust Documentation](https://docs.locust.io/)
- [k6 Documentation](https://k6.io/docs/)

