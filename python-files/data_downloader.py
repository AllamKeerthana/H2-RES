"""
Complete NASA POWER Data Downloader for H2-RES Project
This script downloads ALL necessary data:
- Wind speed (for wind turbines)
- Solar irradiance (for PV panels)
- Temperature (for model accuracy)
- Generates electrical load profile

NO API KEY NEEDED - Completely FREE
"""

import requests
import pandas as pd
import numpy as np
import os
from datetime import datetime
import time

class NASADataDownloader:
    """Download complete dataset from NASA POWER API"""
    
    def __init__(self, output_dir='data'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        print("=" * 70)
        print("🛰️  NASA POWER DATA DOWNLOADER FOR H2-RES")
        print("=" * 70)
    
    def download_weather_data(self, latitude, longitude, start_date, end_date):
        """
        Download weather data from NASA POWER API
        
        Args:
            latitude: Location latitude (e.g., 39.5 for Hebei, China)
            longitude: Location longitude (e.g., 116.4 for Hebei, China)
            start_date: Start date as 'YYYYMMDD' (e.g., '20230101')
            end_date: End date as 'YYYYMMDD' (e.g., '20231231')
        
        Returns:
            DataFrame with complete weather data
        """
        print(f"\n📡 Connecting to NASA POWER API...")
        print(f"   Location: Lat={latitude}, Lon={longitude}")
        print(f"   Period: {start_date} to {end_date}")
        print(f"   This may take 1-3 minutes for a full year...")
        
        # NASA POWER API endpoint
        base_url = "https://power.larc.nasa.gov/api/temporal/hourly/point"
        
        # Request parameters - exactly what we need for H2-RES
        parameters = [
            "WS10M",              # Wind speed at 10m height (m/s)
            "WS50M",              # Wind speed at 50m height (m/s) - better for turbines
            "ALLSKY_SFC_SW_DWN",  # Solar irradiance - all sky (W/m²)
            "T2M",                # Temperature at 2m (°C)
            "RH2M",               # Relative humidity (%)
            "PS",                 # Surface pressure (kPa)
        ]
        
        params = {
            "parameters": ",".join(parameters),
            "community": "RE",      # Renewable Energy community dataset
            "longitude": longitude,
            "latitude": latitude,
            "start": start_date,
            "end": end_date,
            "format": "JSON",
            "time-standard": "UTC"
        }
        
        try:
            # Make request with timeout
            print("\n⏳ Downloading... (please wait)")
            response = requests.get(base_url, params=params, timeout=180)
            response.raise_for_status()
            
            print("✅ Download complete! Processing data...")
            data = response.json()
            
            # Extract all parameters
            wind_10m = data['properties']['parameter']['WS10M']
            wind_50m = data['properties']['parameter']['WS50M']
            solar = data['properties']['parameter']['ALLSKY_SFC_SW_DWN']
            temp = data['properties']['parameter']['T2M']
            humidity = data['properties']['parameter']['RH2M']
            pressure = data['properties']['parameter']['PS']
            
            # Create DataFrame
            timestamps = list(wind_10m.keys())
            
            df = pd.DataFrame({
                'timestamp': pd.to_datetime(timestamps, format='%Y%m%d%H'),
                'wind_speed_10m_ms': list(wind_10m.values()),
                'wind_speed_50m_ms': list(wind_50m.values()),
                'irradiance_wm2': list(solar.values()),
                'temperature_c': list(temp.values()),
                'humidity_percent': list(humidity.values()),
                'pressure_kpa': list(pressure.values())
            })
            
            # Data cleaning
            print("🧹 Cleaning data...")
            
            # NASA uses -999 for missing values
            df = df.replace(-999, np.nan)
            
            # Interpolate missing values
            df = df.interpolate(method='linear', limit_direction='both')
            
            # If still NaN, use forward/backward fill
            df = df.fillna(method='ffill').fillna(method='bfill')
            
            # Ensure non-negative values for physical quantities
            df['wind_speed_10m_ms'] = df['wind_speed_10m_ms'].clip(lower=0)
            df['wind_speed_50m_ms'] = df['wind_speed_50m_ms'].clip(lower=0)
            df['irradiance_wm2'] = df['irradiance_wm2'].clip(lower=0)
            
            # Add derived columns useful for modeling
            df['day_of_year'] = df['timestamp'].dt.dayofyear
            df['hour_of_day'] = df['timestamp'].dt.hour
            df['month'] = df['timestamp'].dt.month
            df['is_daytime'] = ((df['hour_of_day'] >= 6) & (df['hour_of_day'] <= 18)).astype(int)
            
            print(f"\n✅ Weather data processed successfully!")
            print(f"   Total records: {len(df)}")
            print(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
            
            return df
            
        except requests.exceptions.Timeout:
            print("❌ Request timed out. NASA server might be slow.")
            print("   Try again or use a shorter date range.")
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Error downloading data: {e}")
            print("   Check your internet connection.")
            return None
            
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return None
    
    def generate_load_profile(self, timestamps, base_load_kw=500, 
                             peak_load_kw=1200, industrial=False):
        """
        Generate realistic electrical load profile
        
        Args:
            timestamps: DatetimeIndex from weather data
            base_load_kw: Minimum load (default: 500 kW)
            peak_load_kw: Maximum expected load (default: 1200 kW)
            industrial: If True, flatter profile; if False, residential pattern
        
        Returns:
            Array of load values in kW
        """
        print("\n⚡ Generating electrical load profile...")
        
        n = len(timestamps)
        hour = timestamps.dt.hour.values
        day_of_year = timestamps.dt.dayofyear.values
        day_of_week = timestamps.dt.dayofweek.values
        
        if industrial:
            # Industrial load: more constant, 5-day pattern
            daily = 200 * (0.5 + 0.5 * np.sin(2 * np.pi * hour / 24))
            weekend_factor = np.where(day_of_week >= 5, 0.6, 1.0)  # Lower on weekends
        else:
            # Residential/commercial: morning and evening peaks
            morning_peak = 0.3 * np.sin(2 * np.pi * (hour - 8) / 24)
            evening_peak = 0.5 * np.sin(2 * np.pi * (hour - 19) / 24)
            daily = 300 * (morning_peak + evening_peak + 0.4)
            weekend_factor = np.where(day_of_week >= 5, 0.85, 1.0)
        
        # Seasonal variation (heating in winter, cooling in summer)
        seasonal = 200 * np.abs(np.sin(2 * np.pi * day_of_year / 365))
        
        # Random fluctuations (equipment switching, etc.)
        np.random.seed(42)  # For reproducibility
        random_variation = np.random.normal(0, 50, n)
        
        # Combine all factors
        load = (base_load_kw + daily + seasonal) * weekend_factor + random_variation
        
        # Ensure within reasonable bounds
        load = np.clip(load, base_load_kw * 0.5, peak_load_kw)
        
        print(f"✅ Load profile generated")
        print(f"   Min load: {load.min():.0f} kW")
        print(f"   Average load: {load.mean():.0f} kW")
        print(f"   Max load: {load.max():.0f} kW")
        
        return load
    
    def create_complete_dataset(self, latitude, longitude, start_date, end_date,
                               base_load_kw=500, industrial=False):
        """
        Create complete H2-RES dataset with weather + load
        
        Args:
            latitude, longitude: Location coordinates
            start_date, end_date: Date range in 'YYYYMMDD' format
            base_load_kw: Base electrical load
            industrial: Load profile type
        
        Returns:
            Complete DataFrame ready for H2-RES simulation
        """
        print("\n" + "=" * 70)
        print("🌍 CREATING COMPLETE H2-RES DATASET")
        print("=" * 70)
        
        # Step 1: Download weather data
        df = self.download_weather_data(latitude, longitude, start_date, end_date)
        
        if df is None:
            print("\n❌ Failed to create dataset")
            return None
        
        # Step 2: Generate load profile
        df['load_kw'] = self.generate_load_profile(
            df['timestamp'], 
            base_load_kw=base_load_kw,
            industrial=industrial
        )
        
        # Step 3: Calculate useful statistics
        print("\n📊 DATASET STATISTICS:")
        print("-" * 70)
        
        stats = {
            'Wind Speed (50m)': df['wind_speed_50m_ms'],
            'Solar Irradiance': df['irradiance_wm2'],
            'Temperature': df['temperature_c'],
            'Electrical Load': df['load_kw']
        }
        
        for name, series in stats.items():
            print(f"\n{name}:")
            print(f"  Min:    {series.min():8.1f}")
            print(f"  Mean:   {series.mean():8.1f}")
            print(f"  Max:    {series.max():8.1f}")
            print(f"  Std:    {series.std():8.1f}")
        
        # Step 4: Save to CSV
        filepath = f'{self.output_dir}/complete_dataset.csv'
        df.to_csv(filepath, index=False)
        
        print("\n" + "=" * 70)
        print(f"✅ DATASET SAVED: {filepath}")
        print("=" * 70)
        print(f"\n📁 File contains {len(df)} hourly records")
        print(f"   Columns: {', '.join(df.columns)}")
        print(f"\n🚀 Ready to use for H2-RES simulation!")
        
        return df
    
    def quick_download(self, days=30):
        """
        Quick download for testing (default: 1 month)
        Uses Hebei Province location from the paper
        """
        end = datetime.now()
        start = end - pd.Timedelta(days=days)
        
        return self.create_complete_dataset(
            latitude=39.5,     # Hebei Province, China
            longitude=116.4,
            start_date=start.strftime('%Y%m%d'),
            end_date=end.strftime('%Y%m%d'),
            base_load_kw=500,
            industrial=False
        )


# ============================================================================
# USAGE EXAMPLES
# ============================================================================

def example_full_year():
    """Download full year of data (recommended for paper replication)"""
    print("\n🎯 DOWNLOADING FULL YEAR (365 days)")
    print("   This will take 2-3 minutes...")
    
    downloader = NASADataDownloader()
    
    df = downloader.create_complete_dataset(
        latitude=39.5,      # Hebei Province, China (from paper)
        longitude=116.4,
        start_date='20230101',
        end_date='20231231',
        base_load_kw=500,
        industrial=False    # Residential/commercial pattern
    )
    
    return df

def example_quick_test():
    """Quick 30-day download for immediate testing"""
    print("\n🎯 QUICK TEST (30 days)")
    print("   Fast download for immediate coding...")
    
    downloader = NASADataDownloader()
    df = downloader.quick_download(days=30)
    
    return df

def example_custom_location():
    """Download for custom location"""
    print("\n🎯 CUSTOM LOCATION")
    
    downloader = NASADataDownloader()
    
    # Example: California, USA
    df = downloader.create_complete_dataset(
        latitude=36.7,
        longitude=-119.7,
        start_date='20230101',
        end_date='20230331',  # 3 months
        base_load_kw=800,     # Higher base load
        industrial=True       # Industrial load pattern
    )
    
    return df


if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════════════╗
║                   NASA DATA DOWNLOADER                             ║
║                   Choose an option:                                ║
╚════════════════════════════════════════════════════════════════════╝
    
    Option 1: Full year (recommended) - Takes 2-3 minutes
    Option 2: Quick test (30 days) - Takes 30 seconds
    Option 3: Custom location/period
    """)
    
    choice = input("Enter choice (1/2/3) or press Enter for Option 1: ").strip()
    
    if choice == '2':
        df = example_quick_test()
    elif choice == '3':
        print("\nCustom download selected.")
        print("Edit the example_custom_location() function with your parameters.")
        df = example_custom_location()
    else:
        df = example_full_year()
    
    if df is not None:
        print("\n" + "=" * 70)
        print("✅ SUCCESS! You can now:")
        print("   1. Check data/complete_dataset.csv")
        print("   2. Start building component models")
        print("   3. Run simulations")
        print("=" * 70)
    else:
        print("\n" + "=" * 70)
        print("❌ Download failed. Check your internet connection.")
        print("=" * 70)