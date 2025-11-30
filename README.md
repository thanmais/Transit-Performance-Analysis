# Transit Performance Analysis

A data engineering solution for analyzing courier logistics network transit performance. This project processes shipment tracking data to calculate transit efficiency metrics and generate comprehensive performance reports.

## Overview

This solution analyzes detailed shipment tracking information to:
- Extract and flatten transit event data from JSON format
- Calculate transit performance metrics (facility touchpoints, transit times, velocity)
- Classify service types and delivery characteristics
- Generate detailed shipment-level and aggregated summary reports

## Features

### Data Processing
- Handles MongoDB timestamp format (`$numberLong`) and ISO string timestamps
- Converts all timestamps to IST (Indian Standard Time)
- Handles missing/null values gracefully
- Supports multiple weight units (KG, LB, OZ) with automatic conversion
- Processes nested JSON structures with safe field extraction

### Metrics Calculated

**Per Shipment:**
- Tracking number, service type, carrier code
- Package weight (converted to KG) and packaging type
- Origin and destination location details
- Pickup and delivery timestamps (IST)
- Total transit time in hours
- Number of unique facilities visited
- Number of in-transit events
- Time in inter-facility transit
- Average hours per facility
- Express service classification
- Delivery location type
- Out-for-delivery attempts
- First attempt delivery success
- Total events count

**Summary Statistics:**
- Overall transit time metrics (mean, median, std dev, min, max)
- Facility metrics (average, median, mode)
- Service type comparison (grouped by service type)
- Delivery performance metrics

## Requirements

```python
pandas
numpy
pytz
```

Install dependencies:
```bash
pip install pandas numpy pytz
```

## Usage

1. Place the JSON dataset file in the same directory as the script
2. Update the filename in the script if different from `Swift Assignment 4 - Dataset (2).json`
3. Run the script:

```bash
python transit_performance_analysis.py
```

## Output Files

### transit_performance_detailed.csv
Detailed shipment-level data with all calculated metrics. Contains one row per shipment with:
- Shipment identifiers and service information
- Package and location details
- Transit time metrics
- Facility visit statistics
- Delivery performance indicators

### transit_performance_summary.csv
Aggregated summary statistics including:
- Overall performance metrics across all shipments
- Service type breakdowns
- Delivery performance percentages
- Facility efficiency metrics

## Data Structure

The script expects JSON data with the following structure:
- Root level: Array of tracking records
- Each record contains `trackDetails` array
- Each track detail includes:
  - `trackingNumber`: Unique shipment identifier
  - `service`: Service type and description
  - `carrierCode`: Carrier identifier
  - `packageWeight`: Weight value and units
  - `packaging`: Packaging type
  - `shipperAddress`: Origin location details
  - `destinationAddress`: Destination location details
  - `events`: Array of transit events with timestamps, types, descriptions, and locations
  - `deliveryLocationType`: Final delivery location classification

## Key Functions

- `parse_timestamp()`: Handles multiple timestamp formats (MongoDB $numberLong and ISO strings)
- `to_ist()`: Converts UTC timestamps to Indian Standard Time
- `safe_get()`: Safely extracts nested dictionary values with default fallbacks
- `extract_shipment_data()`: Main extraction function that processes all shipments
- `generate_summary()`: Creates aggregated summary statistics

## Edge Cases Handled

- Missing or null values in any field
- Empty events arrays
- Duplicate events at same timestamp
- Missing address information (city, state, postal code)
- Incomplete event sequences
- Different timestamp formats
- Missing nested fields

## Notes

- Timestamps are automatically converted to IST (Asia/Kolkata timezone)
- Weight units are normalized to KG
- Facilities are identified by unique combinations of city, state, and postal code
- Express service classification is based on service type keywords (EXPRESS, PRIORITY, FIRST)
- Out-for-delivery events are identified by event type 'OD' or descriptions containing "out for delivery" or "on vehicle"

## Author

Data Engineering Assignment Solution

