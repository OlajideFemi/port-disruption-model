import pandas as pd

import numpy as np

import matplotlib.pyplot as plt

from datetime import datetime, timedelta


# Load your data

df = pd.read_csv('fy24_25_port_daily_data.csv')

df['date'] = pd.to_datetime(df['date'])


class PortDisruptionModel:

"""Queueing model for port disruption scenarios using actual port data"""


def __init__(self, df):

self.df = df

self.ports = df['portname'].unique()

print(f"Loaded data for {len(self.ports)} ports: {', '.join(self.ports)}")


def analyze_port(self, port_name):

"""Calculate baseline statistics for a specific port"""

port_df = self.df[self.df['portname'] == port_name].copy()

port_df = port_df.sort_values('date')


# Basic statistics

stats = {

'port': port_name,

'country': port_df['country'].iloc[0],

'days': len(port_df),

'total_calls': port_df['portcalls_roro'].sum(),

'mean_calls': port_df['portcalls_roro'].mean(),

'std_calls': port_df['portcalls_roro'].std(),

'max_calls': port_df['portcalls_roro'].max(),

'zero_days': (port_df['portcalls_roro'] == 0).sum(),

'pct_zero': (port_df['portcalls_roro'] == 0).mean() * 100

}


# Weekly pattern

port_df['day_of_week'] = port_df['date'].dt.dayofweek

weekly = port_df.groupby('day_of_week')['portcalls_roro'].agg(['mean', 'std'])


return stats, weekly, port_df


def simulate_disruption(self, port_name, disruption_date, duration_days,

capacity_reduction_pct, use_historical=True):

"""

Simulate queue buildup during disruption


Parameters:

- port_name: Name of port

- disruption_date: Start date (YYYY-MM-DD)

- duration_days: How long disruption lasts

- capacity_reduction_pct: % reduction in processing capacity

- use_historical: If True, use actual arrival patterns; if False, use average

"""


# Get port data

port_df = self.df[self.df['portname'] == port_name].copy()

port_df = port_df.sort_values('date')


# Calculate baseline (use 60 days before disruption)

baseline_end = pd.to_datetime(disruption_date) - timedelta(days=1)

baseline_start = baseline_end - timedelta(days=60)

baseline = port_df[

(port_df['date'] >= baseline_start) &

(port_df['date'] <= baseline_end)

]


if len(baseline) < 30:

print(f"Warning: Only {len(baseline)} days in baseline, using all available data")

baseline = port_df[port_df['date'] < pd.to_datetime(disruption_date)]


# Calculate arrival rate (λ) from baseline

lambda_mean = baseline['portcalls_roro'].mean()

lambda_std = baseline['portcalls_roro'].std()


# Get processing rate (μ) - assume normal capacity can handle peak + 20%

peak_day = baseline['portcalls_roro'].max()

mu_normal = peak_day * 1.2 # 20% spare capacity


# Disrupted processing rate

mu_disrupted = mu_normal * (1 - capacity_reduction_pct/100)


print(f"\n{'='*60}")

print(f"DISRUPTION SIMULATION: {port_name}")

print('='*60)

print(f"Baseline period: {baseline_start.date()} to {baseline_end.date()}")

print(f"Normal arrival rate (λ): {lambda_mean:.2f} calls/day (σ={lambda_std:.2f})")

print(f"Normal capacity (μ): {mu_normal:.2f} calls/day")

print(f"Disrupted capacity ({capacity_reduction_pct}% reduction): {mu_disrupted:.2f} calls/day")


# Run simulation

simulation_days = duration_days + 30 # Include recovery period

sim_dates = [pd.to_datetime(disruption_date) + timedelta(days=i)

for i in range(simulation_days)]


# Use actual arrivals if available, otherwise use random from baseline distribution

queue = 0

results = []


for i, sim_date in enumerate(sim_dates):

# Get actual arrival if in historical data

hist_row = port_df[port_df['date'] == sim_date]


if use_historical and not hist_row.empty:

arrivals = hist_row['portcalls_roro'].iloc[0]

else:

# Simulate arrivals using baseline distribution

arrivals = max(0, np.random.normal(lambda_mean, lambda_std))


# Determine processing capacity

if i < duration_days:

# During disruption

capacity = mu_disrupted

else:

# Recovery period - capacity returns to normal

capacity = mu_normal


# Queueing logic

if queue > 0:

# Process queue first

processed = min(capacity, queue + arrivals)

queue = queue + arrivals - processed

else:

# No queue, process what we can

if arrivals <= capacity:

queue = 0

else:

queue = arrivals - capacity


# Calculate wait time

if queue > 0 and capacity > 0:

wait_time_hours = (queue / capacity) * 24

else:

wait_time_hours = 0


results.append({

'date': sim_date,

'day': i,

'arrivals': arrivals,

'capacity': capacity,

'queue': queue,

'wait_time_hours': wait_time_hours,

'phase': 'disruption' if i < duration_days else 'recovery'

})


results_df = pd.DataFrame(results)


# Summary statistics

peak_queue = results_df['queue'].max()

peak_wait = results_df['wait_time_hours'].max()

total_disrupted = results_df[results_df['phase'] == 'disruption']['arrivals'].sum()

total_processed = (results_df[results_df['phase'] == 'disruption']['capacity'].sum() *

results_df[results_df['phase'] == 'disruption']['day'].count())


print(f"\n📈 SIMULATION RESULTS:")

print(f" Peak queue: {peak_queue:.0f} vessels")

print(f" Peak wait time: {peak_wait:.1f} hours")

print(f" Total arrivals during disruption: {total_disrupted:.0f}")

print(f" Total processing capacity during disruption: {total_processed:.0f}")


if total_disrupted > total_processed:

backlog = total_disrupted - total_processed

print(f" ⚠ BACKLOG: {backlog:.0f} vessels remain after disruption")

print(f" Recovery time: {results_df[results_df['queue']==0].index[0] - duration_days + 1:.0f} days")


return results_df


def run_scenarios(self, port_name):

"""Run multiple disruption scenarios for a port"""


scenarios = [

{'name': 'Minor (10% reduction, 3 days)', 'reduction': 10, 'duration': 3},

{'name': 'Moderate (25% reduction, 7 days)', 'reduction': 25, 'duration': 7},

{'name': 'Major (50% reduction, 14 days)', 'reduction': 50, 'duration': 14},

{'name': 'Severe (75% reduction, 5 days)', 'reduction': 75, 'duration': 5},

]


# Find a typical week in summer 2025

summer_data = self.df[

(self.df['portname'] == port_name) &

(self.df['date'] >= '2025-06-01') &

(self.df['date'] <= '2025-08-31')

]


if not summer_data.empty:

# Pick a random Tuesday in summer (typical busy day)

tuesdays = summer_data[summer_data['date'].dt.dayofweek == 1]

if not tuesdays.empty:

disruption_date = tuesdays.iloc[len(tuesdays)//2]['date']

else:

disruption_date = '2025-07-01'

else:

disruption_date = '2025-07-01'


print(f"\n{'='*60}")

print(f"RUNNING SCENARIOS FOR {port_name}")

print(f"Disruption start date: {disruption_date}")

print('='*60)


results = {}

for scenario in scenarios:

print(f"\n▶ Scenario: {scenario['name']}")

sim_df = self.simulate_disruption(

port_name,

disruption_date,

scenario['duration'],

scenario['reduction']

)

results[scenario['name']] = sim_df


return results


# Initialize model

model = PortDisruptionModel(df)


# 1. Analyze each port's baseline

print("\n" + "="*60)

print("PORT BASELINE STATISTICS")

print("="*60)


for port in model.ports:

stats, weekly, _ = model.analyze_port(port)

print(f"\n📊 {port} ({stats['country']}):")

print(f" Daily RoRo calls: mean={stats['mean_calls']:.2f}, std={stats['std_calls']:.2f}")

print(f" Total calls (677 days): {stats['total_calls']:.0f}")

print(f" Zero days: {stats['zero_days']} ({stats['pct_zero']:.1f}%)")

print(f" Weekly pattern:")

for dow in range(7):

day_name = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][dow]

mean = weekly.loc[dow, 'mean'] if dow in weekly.index else 0

print(f" {day_name}: {mean:.2f}")


# 2. Run scenarios for Zeebrugge (busiest RoRo port)

zeebrugge_scenarios = model.run_scenarios('Zeebrugge')


# 3. Run scenarios for Southampton

southampton_scenarios = model.run_scenarios('Southampton')


# 4. Save all simulation results

for port in model.ports:

port_df = df[df['portname'] == port].copy()

port_df.to_csv(f'{port.lower()}_daily_data.csv', index=False)


print("\n✅ All data saved to CSV files")

