import os
import sqlite3
import json
import numpy as np
import pandas as pd

class NpEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        if isinstance(obj, (np.floating, np.float64, np.float32)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NpEncoder, self).default(obj)


def run_attribution_analysis(data_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    
    # Load datasets
    db_path = os.path.join(data_dir, 'marketing_analytics.db')
    conn = sqlite3.connect(db_path)
    
    df_spend = pd.read_sql("SELECT * FROM campaign_spend", conn)
    df_journeys = pd.read_sql("SELECT * FROM user_journeys ORDER BY user_id, timestamp", conn)
    conn.close()
    
    # Ensure data types
    df_journeys['converted'] = df_journeys['converted'].astype(int)
    df_journeys['revenue'] = df_journeys['revenue'].astype(float)
    df_spend['spend'] = df_spend['spend'].astype(float)
    df_spend['clicks'] = df_spend['clicks'].astype(int)
    df_spend['impressions'] = df_spend['impressions'].astype(int)
    
    # Get total spend, impressions, clicks by channel
    channel_spend = df_spend.groupby('channel').agg({
        'spend': 'sum',
        'impressions': 'sum',
        'clicks': 'sum'
    }).reset_index()
    
    # Identify unique channels
    all_channels = sorted(df_journeys['channel'].unique().tolist())
    
    # Pre-process journeys
    # Group sessions by user to reconstruct paths
    user_journeys = df_journeys.groupby('user_id').agg({
        'channel': list,
        'converted': list,
        'revenue': list
    }).reset_index()
    
    # Add journey level attributes
    user_journeys['path'] = user_journeys['channel']
    user_journeys['has_converted'] = user_journeys['converted'].apply(lambda x: 1 in x)
    user_journeys['total_revenue'] = user_journeys['revenue'].apply(sum)
    user_journeys['path_length'] = user_journeys['path'].apply(len)
    
    # -------------------------------------------------------------------------
    # 1. Rules-Based Attribution Models
    # -------------------------------------------------------------------------
    
    fta_conversions = {c: 0.0 for c in all_channels}
    lta_conversions = {c: 0.0 for c in all_channels}
    linear_conversions = {c: 0.0 for c in all_channels}
    ushaped_conversions = {c: 0.0 for c in all_channels}
    
    fta_revenue = {c: 0.0 for c in all_channels}
    lta_revenue = {c: 0.0 for c in all_channels}
    linear_revenue = {c: 0.0 for c in all_channels}
    ushaped_revenue = {c: 0.0 for c in all_channels}
    
    for idx, row in user_journeys.iterrows():
        if row['has_converted']:
            path = row['path']
            rev = row['total_revenue']
            n = len(path)
            
            # First Touch
            fta_conversions[path[0]] += 1.0
            fta_revenue[path[0]] += rev
            
            # Last Touch
            lta_conversions[path[-1]] += 1.0
            lta_revenue[path[-1]] += rev
            
            # Linear
            for ch in path:
                linear_conversions[ch] += 1.0 / n
                linear_revenue[ch] += rev / n
                
            # U-Shaped (Position-Based): 40% First, 40% Last, 20% Middle
            if n == 1:
                ushaped_conversions[path[0]] += 1.0
                ushaped_revenue[path[0]] += rev
            elif n == 2:
                ushaped_conversions[path[0]] += 0.5
                ushaped_conversions[path[1]] += 0.5
                ushaped_revenue[path[0]] += rev * 0.5
                ushaped_revenue[path[1]] += rev * 0.5
            else:
                ushaped_conversions[path[0]] += 0.4
                ushaped_revenue[path[0]] += rev * 0.4
                ushaped_conversions[path[-1]] += 0.4
                ushaped_revenue[path[-1]] += rev * 0.4
                
                mid_weight = 0.2 / (n - 2)
                for i in range(1, n - 1):
                    ushaped_conversions[path[i]] += mid_weight
                    ushaped_revenue[path[i]] += rev * mid_weight

    # -------------------------------------------------------------------------
    # 2. Data-Driven Attribution Model (Markov Chain)
    # -------------------------------------------------------------------------
    
    # Count transitions
    transitions = {}
    for idx, row in user_journeys.iterrows():
        path = row['path']
        converted = row['has_converted']
        
        # Start state
        start_state = 'Start'
        first_touch = path[0]
        transitions[(start_state, first_touch)] = transitions.get((start_state, first_touch), 0) + 1
        
        # Intermediate transitions
        for i in range(len(path) - 1):
            s_from = path[i]
            s_to = path[i+1]
            transitions[(s_from, s_to)] = transitions.get((s_from, s_to), 0) + 1
            
        # Final state transitions
        last_touch = path[-1]
        if converted:
            transitions[(last_touch, 'Conversion')] = transitions.get((last_touch, 'Conversion'), 0) + 1
        else:
            transitions[(last_touch, 'Null')] = transitions.get((last_touch, 'Null'), 0) + 1
            
    # Compile list of states
    states = all_channels.copy()
    
    # Calculate transition probabilities
    # We want a transition matrix for transient states (Start and Channels)
    # Plus transitions from them to absorbing states (Conversion, Null)
    all_states_list = ['Start'] + states
    
    def solve_markov_chain(removed_channel=None):
        # We solve the linear system for the probability of conversion from each state
        # V_i = P(Conversion | state_i)
        # For transient state i:
        # V_i = P(Conversion | i) + sum_j P(j | i) * V_j
        # We can construct coefficient matrix A and constant vector B
        # System: A * V = B
        
        n_states = len(states)
        A = np.eye(n_states)
        B = np.zeros(n_states)
        
        # Map channel name to index in solver
        ch_to_idx = {ch: idx for idx, ch in enumerate(states)}
        
        for i, ch in enumerate(states):
            if ch == removed_channel:
                # If a channel is removed, its conversion probability V_ch = 0
                # A[i, i] = 1, B[i] = 0 (already set to 0)
                continue
                
            # Get all outbound transitions from state ch
            out_transitions = {k[1]: v for k, v in transitions.items() if k[0] == ch}
            total_out = sum(out_transitions.values())
            
            if total_out == 0:
                continue
                
            # If the transition goes to the removed channel, in effect it goes to Null (V = 0),
            # so we just ignore it in the linear combination (it is a transition to a state with V = 0)
            
            # Transition to Conversion (absorbing state with V = 1)
            p_conversion = out_transitions.get('Conversion', 0) / total_out
            B[i] = p_conversion
            
            # Transitions to other transient channel states
            for next_ch in states:
                if next_ch == removed_channel:
                    continue
                p_next = out_transitions.get(next_ch, 0) / total_out
                A[i, ch_to_idx[next_ch]] -= p_next
                
        # Solve system of equations
        try:
            V = np.linalg.solve(A, B)
        except np.linalg.LinAlgError:
            # Fallback if singular matrix (should not happen with realistic data)
            V = np.zeros(n_states)
            
        # Probability of conversion starting from Start state
        start_transitions = {k[1]: v for k, v in transitions.items() if k[0] == 'Start'}
        total_start = sum(start_transitions.values())
        
        p_conv_start = 0.0
        for ch in states:
            if ch == removed_channel:
                continue
            p_ch = start_transitions.get(ch, 0) / total_start
            p_conv_start += p_ch * V[ch_to_idx[ch]]
            
        return p_conv_start, V
    
    # Calculate base conversion probability
    base_prob, channel_probs = solve_markov_chain()
    
    # Calculate removal effect for each channel
    removal_effects = {}
    for ch in states:
        prob_without_ch, _ = solve_markov_chain(removed_channel=ch)
        removal_effect = 1.0 - (prob_without_ch / base_prob)
        removal_effects[ch] = max(0.0, removal_effect) # Ensure non-negative
        
    # Normalize removal effects to sum to 1.0
    sum_re = sum(removal_effects.values())
    if sum_re > 0:
        markov_weights = {ch: re / sum_re for ch, re in removal_effects.items()}
    else:
        markov_weights = {ch: 1.0 / len(states) for ch in states}
        
    # Distribute total conversions and total revenue using Markov weights
    total_convs = sum(user_journeys[user_journeys['has_converted']]['has_converted'])
    total_rev = sum(user_journeys['total_revenue'])
    
    markov_conversions = {ch: markov_weights[ch] * total_convs for ch in states}
    markov_revenue = {ch: markov_weights[ch] * total_rev for ch in states}
    
    # -------------------------------------------------------------------------
    # 3. Assemble Consolidated Metrics DataFrame
    # -------------------------------------------------------------------------
    
    records = []
    for ch in all_channels:
        # Spend, clicks, impressions
        spend_row = channel_spend[channel_spend['channel'] == ch]
        spend = spend_row['spend'].values[0] if len(spend_row) > 0 else 0.0
        clicks = spend_row['clicks'].values[0] if len(spend_row) > 0 else 0
        impressions = spend_row['impressions'].values[0] if len(spend_row) > 0 else 0
        
        # Calculate basic CPC, CTR
        ctr = clicks / impressions if impressions > 0 else 0.0
        cpc = spend / clicks if clicks > 0 else 0.0
        
        records.append({
            'channel': ch,
            'spend': spend,
            'impressions': impressions,
            'clicks': clicks,
            'ctr': ctr,
            'cpc': cpc,
            
            # First Touch Metrics
            'fta_conversions': fta_conversions[ch],
            'fta_revenue': fta_revenue[ch],
            'fta_cac': spend / fta_conversions[ch] if fta_conversions[ch] > 0 and spend > 0 else 0.0,
            'fta_roas': fta_revenue[ch] / spend if spend > 0 else 0.0,
            
            # Last Touch Metrics
            'lta_conversions': lta_conversions[ch],
            'lta_revenue': lta_revenue[ch],
            'lta_cac': spend / lta_conversions[ch] if lta_conversions[ch] > 0 and spend > 0 else 0.0,
            'lta_roas': lta_revenue[ch] / spend if spend > 0 else 0.0,
            
            # Linear Metrics
            'linear_conversions': linear_conversions[ch],
            'linear_revenue': linear_revenue[ch],
            'linear_cac': spend / linear_conversions[ch] if linear_conversions[ch] > 0 and spend > 0 else 0.0,
            'linear_roas': linear_revenue[ch] / spend if spend > 0 else 0.0,
            
            # U-Shaped Metrics
            'ushaped_conversions': ushaped_conversions[ch],
            'ushaped_revenue': ushaped_revenue[ch],
            'ushaped_cac': spend / ushaped_conversions[ch] if ushaped_conversions[ch] > 0 and spend > 0 else 0.0,
            'ushaped_roas': ushaped_revenue[ch] / spend if spend > 0 else 0.0,
            
            # Markov Chain Metrics
            'markov_conversions': markov_conversions[ch],
            'markov_revenue': markov_revenue[ch],
            'markov_cac': spend / markov_conversions[ch] if markov_conversions[ch] > 0 and spend > 0 else 0.0,
            'markov_roas': markov_revenue[ch] / spend if spend > 0 else 0.0,
            'markov_removal_effect': removal_effects[ch]
        })
        
    df_metrics = pd.DataFrame(records)
    
    # Save the consolidated table to CSV
    metrics_path = os.path.join(output_dir, 'consolidated_channel_metrics.csv')
    df_metrics.to_csv(metrics_path, index=False)
    print(f"Saved consolidated metrics to {metrics_path}.")
    
    # Calculate conversion paths frequency for dashboard path analysis
    path_counts = user_journeys[user_journeys['has_converted']].groupby('path_length').size().reset_index(name='count')
    path_lengths = path_counts.to_dict(orient='records')
    # Top 5 conversion paths
    user_journeys['path_str'] = user_journeys['path'].apply(lambda x: ' -> '.join(x))
    top_paths = user_journeys[user_journeys['has_converted']]['path_str'].value_counts().head(5).to_dict()

    # Calculate transition probability matrix
    transition_matrix = {}
    states_from = ['Start'] + all_channels
    states_to = all_channels + ['Conversion', 'Null']
    
    for s_from in states_from:
        out_transitions = {k[1]: v for k, v in transitions.items() if k[0] == s_from}
        total_out = sum(out_transitions.values())
        transition_matrix[s_from] = {}
        for s_to in states_to:
            if total_out > 0:
                prob = out_transitions.get(s_to, 0) / total_out
            else:
                prob = 0.0
            transition_matrix[s_from][s_to] = round(prob, 4)

    # Save JS file containing structured variables for dashboard
    dashboard_data_path = os.path.join(output_dir, 'data.js')
    
    # Prepare JSON structure
    dashboard_json = {
        'summary': {
            'total_users': int(len(user_journeys)),
            'total_conversions': int(total_convs),
            'conversion_rate': float(total_convs / len(user_journeys)),
            'total_revenue': float(total_rev),
            'total_spend': float(df_spend['spend'].sum()),
            'overall_roas': float(total_rev / df_spend['spend'].sum())
        },
        'channels': records,
        'path_lengths': path_lengths,
        'top_paths': [{'path': k, 'count': int(v)} for k, v in top_paths.items()],
        'transition_matrix': transition_matrix,
        'markov_details': {
            'base_probability': float(base_prob),
            'transitions_count': len(transitions)
        }
    }
    
    with open(dashboard_data_path, 'w') as f:
        f.write(f"const ATTRIBUTION_DATA = {json.dumps(dashboard_json, indent=2, cls=NpEncoder)};")
        
    print(f"Saved dashboard data js to {dashboard_data_path}.")

if __name__ == '__main__':
    data_path = os.path.abspath(r"C:\Users\DELL\.gemini\antigravity\scratch\grito_attribution_framework\data")
    dashboard_path = os.path.abspath(r"C:\Users\DELL\.gemini\antigravity\scratch\grito_attribution_framework\dashboard")
    run_attribution_analysis(data_path, dashboard_path)
