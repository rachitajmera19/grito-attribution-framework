import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

def generate_marketing_data(dest_dir, num_users=5000, days=30):
    os.makedirs(dest_dir, exist_ok=True)
    
    start_date = datetime(2026, 6, 1)
    date_list = [start_date + timedelta(days=x) for x in range(days)]
    
    # Scale parameters to Indian Rupees (INR)
    channels = {
        'Paid Social': {'cpc': 65.0, 'ctr_range': (0.015, 0.025), 'base_daily_budget': 40000, 'volatility': 0.1, 'first_touch_weight': 0.5, 'last_touch_weight': 0.15},
        'Paid Search': {'cpc': 120.0, 'ctr_range': (0.03, 0.05), 'base_daily_budget': 60000, 'volatility': 0.08, 'first_touch_weight': 0.2, 'last_touch_weight': 0.45},
        'Email': {'cpc': 4.0, 'ctr_range': (0.08, 0.12), 'base_daily_budget': 4000, 'volatility': 0.05, 'first_touch_weight': 0.05, 'last_touch_weight': 0.6},
        'Referral': {'cpc': 0.00, 'ctr_range': (0.01, 0.02), 'base_daily_budget': 0, 'volatility': 0.0, 'first_touch_weight': 0.15, 'last_touch_weight': 0.2},
        'Organic Search': {'cpc': 0.00, 'ctr_range': (0.02, 0.04), 'base_daily_budget': 0, 'volatility': 0.0, 'first_touch_weight': 0.3, 'last_touch_weight': 0.3},
        'Direct': {'cpc': 0.00, 'ctr_range': (0.05, 0.08), 'base_daily_budget': 0, 'volatility': 0.0, 'first_touch_weight': 0.1, 'last_touch_weight': 0.5}
    }
    
    # 1. Generate Campaign Spend Data
    spend_records = []
    
    for date in date_list:
        for channel, config in channels.items():
            if config['base_daily_budget'] > 0:
                budget_multiplier = 1 + np.random.normal(0, config['volatility'])
                daily_spend = config['base_daily_budget'] * budget_multiplier
                cpc = config['cpc'] * (1 + np.random.normal(0, 0.03))
                clicks = int(daily_spend / cpc)
                ctr = random.uniform(*config['ctr_range'])
                impressions = int(clicks / ctr)
            else:
                daily_spend = 0.0
                clicks = int(np.random.poisson(200 if channel == 'Direct' else (150 if channel == 'Organic Search' else 50)))
                ctr = random.uniform(*config['ctr_range'])
                impressions = int(clicks / ctr)
                
            spend_records.append({
                'date': date.strftime('%Y-%m-%d'),
                'channel': channel,
                'impressions': impressions,
                'clicks': clicks,
                'spend': round(daily_spend, 2)
            })
            
    df_spend = pd.DataFrame(spend_records)
    df_spend.to_csv(os.path.join(dest_dir, 'campaign_spend.csv'), index=False)
    print(f"Generated campaign spend data with {len(df_spend)} rows.")
    
    # 2. Generate User Journeys and Sessions
    user_records = []
    
    conversion_paths_pool = [
        ['Paid Social', 'Paid Search', 'Direct'],
        ['Paid Social', 'Organic Search', 'Email'],
        ['Organic Search', 'Referral', 'Paid Search'],
        ['Paid Search', 'Direct'],
        ['Direct'],
        ['Organic Search', 'Email'],
        ['Paid Social', 'Email'],
        ['Paid Social', 'Paid Social', 'Paid Search', 'Email'],
        ['Referral', 'Organic Search', 'Direct'],
        ['Paid Search', 'Paid Search', 'Direct']
    ]
    
    non_conversion_paths_pool = [
        ['Paid Social'],
        ['Paid Social', 'Paid Search'],
        ['Organic Search'],
        ['Referral'],
        ['Paid Social', 'Referral'],
        ['Organic Search', 'Paid Search'],
        ['Direct'],
        ['Direct', 'Paid Social'],
        ['Paid Search'],
        ['Paid Social', 'Organic Search']
    ]
    
    session_id_counter = 100000
    
    for user_idx in range(num_users):
        user_id = f"USR{user_idx+10000:05d}"
        will_convert = random.random() < 0.12 # Overall 12% conversion rate
        
        if will_convert:
            path_idx = random.randint(0, len(conversion_paths_pool) - 1)
            path = conversion_paths_pool[path_idx]
            converted = True
            # Higher revenue in INR for longer paths or direct search (e.g. ₹6,000 - ₹12,000)
            base_rev = 8000 if 'Direct' in path else 6000
            revenue = round(base_rev + np.random.exponential(4000), 2)
        else:
            path_idx = random.randint(0, len(non_conversion_paths_pool) - 1)
            path = non_conversion_paths_pool[path_idx]
            converted = False
            revenue = 0.0
            
        user_start_day = random.randint(0, days - 7)
        user_start_date = start_date + timedelta(days=user_start_day)
        
        current_time = user_start_date + timedelta(hours=random.randint(8, 20), minutes=random.randint(0, 59))
        
        for i, channel in enumerate(path):
            session_id = f"SESS{session_id_counter}"
            session_id_counter += 1
            
            if i > 0:
                days_gap = random.randint(0, 3)
                hours_gap = random.randint(1, 23)
                current_time += timedelta(days=days_gap, hours=hours_gap)
                
            is_conversion_touchpoint = converted and (i == len(path) - 1)
            
            user_records.append({
                'user_id': user_id,
                'session_id': session_id,
                'timestamp': current_time.strftime('%Y-%m-%d %H:%M:%S'),
                'channel': channel,
                'campaign': f"Campaign_{channel.replace(' ', '_')}",
                'page_views': random.randint(1, 4) if not is_conversion_touchpoint else random.randint(3, 8),
                'converted': 1 if is_conversion_touchpoint else 0,
                'revenue': revenue if is_conversion_touchpoint else 0.0
            })
            
    df_journeys = pd.DataFrame(user_records)
    df_journeys['timestamp'] = pd.to_datetime(df_journeys['timestamp'])
    df_journeys = df_journeys.sort_values(by='timestamp').reset_index(drop=True)
    df_journeys['timestamp'] = df_journeys['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
    
    df_journeys.to_csv(os.path.join(dest_dir, 'user_journeys.csv'), index=False)
    print(f"Generated user journeys data with {len(df_journeys)} rows.")
    
    # SQLite
    import sqlite3
    db_path = os.path.join(dest_dir, 'marketing_analytics.db')
    conn = sqlite3.connect(db_path)
    df_spend.to_sql('campaign_spend', conn, if_exists='replace', index=False)
    df_journeys.to_sql('user_journeys', conn, if_exists='replace', index=False)
    conn.close()
    print(f"Created SQLite database at {db_path} containing both tables.")

if __name__ == '__main__':
    dest = os.path.abspath(r"C:\Users\DELL\.gemini\antigravity\scratch\grito_attribution_framework\data")
    generate_marketing_data(dest, num_users=7500, days=30)
