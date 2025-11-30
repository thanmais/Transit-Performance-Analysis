import json
import pandas as pd
import numpy as np
from datetime import datetime
from collections import Counter
import pytz

def parse_timestamp(ts):
    if isinstance(ts, dict) and '$numberLong' in ts:
        return datetime.fromtimestamp(int(ts['$numberLong']) / 1000, tz=pytz.UTC)
    elif isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            if dt.tzinfo is None:
                dt = pytz.UTC.localize(dt)
            return dt
        except:
            return None
    return None

def to_ist(dt):
    if dt is None:
        return None
    ist = pytz.timezone('Asia/Kolkata')
    return dt.astimezone(ist)

def safe_get(data, *keys, default=None):
    for key in keys:
        if isinstance(data, dict):
            data = data.get(key)
        else:
            return default
        if data is None:
            return default
    return data

def extract_shipment_data(data):
    results = []
    
    for record in data:
        track_details = safe_get(record, 'trackDetails', default=[])
        if not track_details:
            continue
            
        for detail in track_details:
            tracking_number = safe_get(detail, 'trackingNumber', default='')
            service_type = safe_get(detail, 'service', 'type', default='')
            service_desc = safe_get(detail, 'service', 'description', default='')
            carrier_code = safe_get(detail, 'carrierCode', default='')
            
            package_weight = safe_get(detail, 'packageWeight', 'value', default=0)
            weight_units = safe_get(detail, 'packageWeight', 'units', default='KG')
            if weight_units != 'KG' and package_weight > 0:
                if weight_units == 'LB':
                    package_weight = package_weight * 0.453592
                elif weight_units == 'OZ':
                    package_weight = package_weight * 0.0283495
            
            packaging_type = safe_get(detail, 'packaging', 'type', default='')
            
            origin_city = safe_get(detail, 'shipperAddress', 'city', default='')
            origin_state = safe_get(detail, 'shipperAddress', 'stateOrProvinceCode', default='')
            origin_pincode = safe_get(detail, 'shipperAddress', 'postalCode', default='')
            
            dest_city = safe_get(detail, 'destinationAddress', 'city', default='')
            dest_state = safe_get(detail, 'destinationAddress', 'stateOrProvinceCode', default='')
            dest_pincode = safe_get(detail, 'destinationAddress', 'postalCode', default='')
            
            events = safe_get(detail, 'events', default=[])
            if not isinstance(events, list):
                events = []
            
            delivery_location_type = safe_get(detail, 'deliveryLocationType', default='')
            
            processed_events = []
            for event in events:
                ts = safe_get(event, 'timestamp', default=None)
                timestamp = parse_timestamp(ts)
                event_type = safe_get(event, 'eventType', default='')
                event_desc = safe_get(event, 'eventDescription', default='')
                arrival_loc = safe_get(event, 'arrivalLocation', default='')
                
                event_city = safe_get(event, 'address', 'city', default='')
                event_state = safe_get(event, 'address', 'stateOrProvinceCode', default='')
                event_pincode = safe_get(event, 'address', 'postalCode', default='')
                
                processed_events.append({
                    'timestamp': timestamp,
                    'eventType': event_type,
                    'eventDescription': event_desc,
                    'arrivalLocation': arrival_loc,
                    'city': event_city,
                    'state': event_state,
                    'postalCode': event_pincode
                })
            
            processed_events.sort(key=lambda x: x['timestamp'] if x['timestamp'] else datetime.min)
            
            facility_locations = set()
            for event in processed_events:
                if event['arrivalLocation'] and 'FACILITY' in event['arrivalLocation']:
                    facility_key = f"{event['city'] or ''}_{event['state'] or ''}_{event['postalCode'] or ''}"
                    if facility_key.strip('_'):
                        facility_locations.add(facility_key)
            
            num_facilities = len(facility_locations)
            
            event_types = [e['eventType'] for e in processed_events if e['eventType']]
            unique_event_types = list(set(event_types))
            
            in_transit_events = [e for e in processed_events if e['eventType'] == 'IT']
            num_in_transit = len(in_transit_events)
            
            pickup_events = [e for e in processed_events if e['eventType'] in ['PU', 'DP'] or 'pickup' in e['eventDescription'].lower() or 'picked up' in e['eventDescription'].lower()]
            delivery_events = [e for e in processed_events if e['eventType'] == 'DL' or 'delivered' in e['eventDescription'].lower()]
            
            pickup_datetime = None
            if pickup_events:
                pickup_datetime = pickup_events[0]['timestamp']
            elif processed_events:
                pickup_datetime = processed_events[0]['timestamp']
            
            delivery_datetime = None
            if delivery_events:
                delivery_datetime = delivery_events[-1]['timestamp']
            elif processed_events:
                delivery_datetime = processed_events[-1]['timestamp']
            
            total_transit_hours = None
            if pickup_datetime and delivery_datetime:
                delta = delivery_datetime - pickup_datetime
                total_transit_hours = delta.total_seconds() / 3600
            
            facility_timestamps = []
            for event in processed_events:
                if event['arrivalLocation'] and 'FACILITY' in event['arrivalLocation'] and event['timestamp']:
                    facility_timestamps.append(event['timestamp'])
            
            time_in_inter_facility_transit = None
            if len(facility_timestamps) >= 2:
                facility_timestamps.sort()
                total_facility_time = (facility_timestamps[-1] - facility_timestamps[0]).total_seconds() / 3600
                time_in_inter_facility_transit = total_facility_time
            
            avg_hours_per_facility = None
            if num_facilities > 0 and total_transit_hours:
                avg_hours_per_facility = total_transit_hours / num_facilities
            
            is_express = False
            if service_type:
                service_upper = service_type.upper()
                if 'EXPRESS' in service_upper or 'PRIORITY' in service_upper or 'FIRST' in service_upper:
                    is_express = True
            
            out_for_delivery_events = [e for e in processed_events if e['eventType'] == 'OD' or 'out for delivery' in e['eventDescription'].lower() or 'on vehicle' in e['eventDescription'].lower()]
            num_ofd_attempts = len(out_for_delivery_events)
            first_attempt_delivery = True if num_ofd_attempts == 1 else (False if num_ofd_attempts > 1 else None)
            
            pickup_datetime_ist = to_ist(pickup_datetime)
            delivery_datetime_ist = to_ist(delivery_datetime)
            
            results.append({
                'tracking_number': tracking_number,
                'service_type': service_type,
                'carrier_code': carrier_code,
                'package_weight_kg': package_weight,
                'packaging_type': packaging_type,
                'origin_city': origin_city,
                'origin_state': origin_state,
                'origin_pincode': origin_pincode,
                'destination_city': dest_city,
                'destination_state': dest_state,
                'destination_pincode': dest_pincode,
                'pickup_datetime_ist': pickup_datetime_ist.strftime('%Y-%m-%d %H:%M:%S') if pickup_datetime_ist else '',
                'delivery_datetime_ist': delivery_datetime_ist.strftime('%Y-%m-%d %H:%M:%S') if delivery_datetime_ist else '',
                'total_transit_hours': total_transit_hours,
                'num_facilities_visited': num_facilities,
                'num_in_transit_events': num_in_transit,
                'time_in_inter_facility_transit_hours': time_in_inter_facility_transit,
                'avg_hours_per_facility': avg_hours_per_facility,
                'is_express_service': is_express,
                'delivery_location_type': delivery_location_type,
                'num_out_for_delivery_attempts': num_ofd_attempts,
                'first_attempt_delivery': first_attempt_delivery,
                'total_events_count': len(processed_events)
            })
    
    return results

def generate_summary(df):
    summary = {}
    
    summary['total_shipments_analyzed'] = len(df)
    
    transit_hours = df['total_transit_hours'].dropna()
    if len(transit_hours) > 0:
        summary['avg_transit_hours'] = transit_hours.mean()
        summary['median_transit_hours'] = transit_hours.median()
        summary['std_dev_transit_hours'] = transit_hours.std()
        summary['min_transit_hours'] = transit_hours.min()
        summary['max_transit_hours'] = transit_hours.max()
    else:
        summary['avg_transit_hours'] = None
        summary['median_transit_hours'] = None
        summary['std_dev_transit_hours'] = None
        summary['min_transit_hours'] = None
        summary['max_transit_hours'] = None
    
    facilities = df['num_facilities_visited'].dropna()
    if len(facilities) > 0:
        summary['avg_facilities_per_shipment'] = facilities.mean()
        summary['median_facilities_per_shipment'] = facilities.median()
        mode_facilities = facilities.mode()
        summary['mode_facilities_per_shipment'] = mode_facilities.iloc[0] if len(mode_facilities) > 0 else None
    else:
        summary['avg_facilities_per_shipment'] = None
        summary['median_facilities_per_shipment'] = None
        summary['mode_facilities_per_shipment'] = None
    
    hours_per_facility = df['avg_hours_per_facility'].dropna()
    if len(hours_per_facility) > 0:
        summary['avg_hours_per_facility'] = hours_per_facility.mean()
        summary['median_hours_per_facility'] = hours_per_facility.median()
    else:
        summary['avg_hours_per_facility'] = None
        summary['median_hours_per_facility'] = None
    
    service_stats = []
    for service_type in df['service_type'].unique():
        if pd.isna(service_type) or service_type == '':
            continue
        service_df = df[df['service_type'] == service_type]
        service_transit = service_df['total_transit_hours'].dropna()
        service_facilities = service_df['num_facilities_visited'].dropna()
        
        service_stat = {
            'service_type': service_type,
            'avg_transit_hours': service_transit.mean() if len(service_transit) > 0 else None,
            'avg_facilities': service_facilities.mean() if len(service_facilities) > 0 else None,
            'count_shipments': len(service_df)
        }
        service_stats.append(service_stat)
    
    first_attempt = df['first_attempt_delivery'].dropna()
    if len(first_attempt) > 0:
        true_count = (first_attempt == True).sum()
        summary['pct_first_attempt_delivery'] = (true_count / len(first_attempt)) * 100
    else:
        summary['pct_first_attempt_delivery'] = None
    
    ofd_attempts = df['num_out_for_delivery_attempts'].dropna()
    if len(ofd_attempts) > 0:
        summary['avg_out_for_delivery_attempts'] = ofd_attempts.mean()
    else:
        summary['avg_out_for_delivery_attempts'] = None
    
    summary_rows = []
    overall_row = summary.copy()
    overall_row['service_type'] = 'ALL'
    overall_row['avg_transit_hours_by_service_type'] = summary['avg_transit_hours']
    overall_row['avg_facilities_by_service_type'] = summary['avg_facilities_per_shipment']
    overall_row['count_shipments_by_service_type'] = summary['total_shipments_analyzed']
    summary_rows.append(overall_row)
    
    for stat in service_stats:
        row = {}
        row['total_shipments_analyzed'] = summary['total_shipments_analyzed']
        row['avg_transit_hours'] = summary['avg_transit_hours']
        row['median_transit_hours'] = summary['median_transit_hours']
        row['std_dev_transit_hours'] = summary['std_dev_transit_hours']
        row['min_transit_hours'] = summary['min_transit_hours']
        row['max_transit_hours'] = summary['max_transit_hours']
        row['avg_facilities_per_shipment'] = summary['avg_facilities_per_shipment']
        row['median_facilities_per_shipment'] = summary['median_facilities_per_shipment']
        row['mode_facilities_per_shipment'] = summary['mode_facilities_per_shipment']
        row['avg_hours_per_facility'] = summary['avg_hours_per_facility']
        row['median_hours_per_facility'] = summary['median_hours_per_facility']
        row['service_type'] = stat['service_type']
        row['avg_transit_hours_by_service_type'] = stat['avg_transit_hours']
        row['avg_facilities_by_service_type'] = stat['avg_facilities']
        row['count_shipments_by_service_type'] = stat['count_shipments']
        row['pct_first_attempt_delivery'] = summary['pct_first_attempt_delivery']
        row['avg_out_for_delivery_attempts'] = summary['avg_out_for_delivery_attempts']
        summary_rows.append(row)
    
    return pd.DataFrame(summary_rows)

with open('Swift Assignment 4 - Dataset (2).json', 'r', encoding='utf-8') as f:
    data = json.load(f)

shipment_data = extract_shipment_data(data)
df = pd.DataFrame(shipment_data)

df.to_csv('transit_performance_detailed.csv', index=False)

summary_df = generate_summary(df)
summary_df.to_csv('transit_performance_summary.csv', index=False)

