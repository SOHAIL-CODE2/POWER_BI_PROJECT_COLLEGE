import os
import random
import pandas as pd

random.seed(42)

BASE_DIR = r"C:\Users\mdsoh\.gemini\antigravity\scratch\crop-production-planning"
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# 1. Dim_Crops
crops_data = [
    ("C01", "Wheat", "Cereal", 120, 450, 20.0, 260, 4.2),
    ("C02", "Rice", "Cereal", 135, 1150, 27.0, 340, 4.8),
    ("C03", "Maize", "Cereal", 105, 550, 24.0, 220, 5.5),
    ("C04", "Soybean", "Oilseed", 100, 500, 25.0, 480, 2.6),
    ("C05", "Groundnut", "Oilseed", 115, 550, 26.5, 620, 2.4),
    ("C06", "Chickpea", "Pulse", 110, 350, 21.0, 720, 1.9),
    ("C07", "Lentil", "Pulse", 105, 320, 19.5, 780, 1.7),
    ("C08", "Cotton", "Cash Crop", 160, 750, 28.0, 1450, 2.2),
    ("C09", "Sugarcane", "Cash Crop", 300, 1650, 29.0, 65, 72.0),
    ("C10", "Potato", "Vegetable", 95, 500, 18.5, 210, 26.0),
]
dim_crops = pd.DataFrame(
    crops_data,
    columns=[
        "Crop_ID",
        "Crop_Name",
        "Category",
        "Growth_Duration_Days",
        "Water_Requirement_mm",
        "Optimal_Temp_C",
        "Base_Price_Per_Ton_USD",
        "Target_Yield_Ton_Ha",
    ],
)

# 2. Dim_Regions
regions_data = [
    ("R01", "North Plains", "Temperate-Subtropical", "Alluvial Loam", 185000, 82.0),
    ("R02", "Central Plateau", "Semi-Arid", "Black Vertisol", 210000, 58.0),
    ("R03", "Eastern Delta", "Humid Subtropical", "Clay Loam", 160000, 76.0),
    ("R04", "Western Drylands", "Arid-Semi-Arid", "Sandy Loam", 140000, 44.0),
    ("R05", "Southern Valley", "Tropical Wet-Dry", "Red Laterite", 175000, 71.0),
]
dim_regions = pd.DataFrame(
    regions_data,
    columns=[
        "Region_ID",
        "Region_Name",
        "Climate_Zone",
        "Soil_Type",
        "Total_Arable_Ha",
        "Irrigation_Coverage_Pct",
    ],
)

# 3. Dim_Seasons
seasons_data = [
    ("S01", "Kharif (Monsoon)", "June", "October"),
    ("S02", "Rabi (Winter)", "November", "March"),
    ("S03", "Zaid (Summer)", "April", "May"),
]
dim_seasons = pd.DataFrame(
    seasons_data,
    columns=["Season_ID", "Season_Name", "Start_Month", "End_Month"],
)

# Valid season-crop suitability mapping
season_crops = {
    "S01": ["C02", "C03", "C04", "C05", "C08", "C09"],
    "S02": ["C01", "C06", "C07", "C10"],
    "S03": ["C03", "C05", "C10"],
}

# Regional yield & rainfall modifiers
region_modifiers = {
    "R01": {"yield_mult": 1.06, "rain_base": 780, "temp_base": 23.0, "cost_mult": 1.02},
    "R02": {"yield_mult": 0.96, "rain_base": 620, "temp_base": 26.5, "cost_mult": 0.95},
    "R03": {"yield_mult": 1.04, "rain_base": 1180, "temp_base": 26.0, "cost_mult": 0.98},
    "R04": {"yield_mult": 0.88, "rain_base": 390, "temp_base": 29.0, "cost_mult": 1.08},
    "R05": {"yield_mult": 1.01, "rain_base": 910, "temp_base": 27.5, "cost_mult": 1.00},
}

season_weather = {
    "S01": {"rain_mult": 1.00, "temp_offset": 2.5},
    "S02": {"rain_mult": 0.25, "temp_offset": -5.5},
    "S03": {"rain_mult": 0.15, "temp_offset": 4.5},
}

crop_lookup = dim_crops.set_index("Crop_ID").to_dict("index")

rows = []
plan_counter = 1

for year in [2022, 2023, 2024, 2025, 2026]:
    # Slight year-over-year agronomy improvement & price inflation
    year_yield_trend = 1.0 + (year - 2022) * 0.015
    year_price_trend = 1.0 + (year - 2022) * 0.028

    for season_id, crop_ids in season_crops.items():
        for region_id, rmod in region_modifiers.items():
            for crop_id in crop_ids:
                cinfo = crop_lookup[crop_id]
                sw = season_weather[season_id]

                # Planned area (Ha)
                base_area = random.uniform(1800, 6500)
                if cinfo["Category"] == "Cereal":
                    base_area *= 1.45
                elif cinfo["Crop_Name"] == "Sugarcane":
                    base_area *= 0.65

                planned_area = round(base_area, 1)
                area_exec_ratio = random.uniform(0.91, 1.06)
                actual_area = round(planned_area * area_exec_ratio, 1)

                # Planned & actual yield (Ton/Ha)
                planned_yield = round(
                    cinfo["Target_Yield_Ton_Ha"] * rmod["yield_mult"] * year_yield_trend, 2
                )
                weather_shock = random.uniform(0.86, 1.11)
                # 2023 had a mild drought in semi-arid/arid regions
                if year == 2023 and region_id in ("R02", "R04") and season_id == "S01":
                    weather_shock *= 0.88
                actual_yield = round(planned_yield * weather_shock, 2)

                planned_prod = round(planned_area * planned_yield, 1)
                actual_prod = round(actual_area * actual_yield, 1)

                # Costs per Ha (USD)
                seed_cost_ha = random.uniform(85, 160) * (1.8 if crop_id in ("C08", "C09", "C10") else 1.0)
                fert_cost_ha = random.uniform(140, 240) * (1.5 if crop_id in ("C09", "C10", "C02") else 1.0)
                irrig_cost_ha = (cinfo["Water_Requirement_mm"] * 0.14) * (1.25 if region_id == "R04" else 0.95)
                labor_cost_ha = random.uniform(180, 310) * (1.6 if crop_id in ("C08", "C09", "C10") else 1.0)

                cost_mult = rmod["cost_mult"] * (1.0 + (year - 2022) * 0.02)
                seed_cost = round(actual_area * seed_cost_ha * cost_mult, 2)
                fert_cost = round(actual_area * fert_cost_ha * cost_mult, 2)
                irrig_cost = round(actual_area * irrig_cost_ha * cost_mult, 2)
                labor_cost = round(actual_area * labor_cost_ha * cost_mult, 2)
                total_cost = round(seed_cost + fert_cost + irrig_cost + labor_cost, 2)

                # Water & Weather
                rainfall = round(rmod["rain_base"] * sw["rain_mult"] * random.uniform(0.82, 1.18), 1)
                avg_temp = round(rmod["temp_base"] + sw["temp_offset"] + random.uniform(-1.2, 1.2), 1)
                # 1 mm over 1 Ha = 10 m3
                water_used_m3 = round(actual_area * cinfo["Water_Requirement_mm"] * 10 * random.uniform(0.90, 1.08), 0)

                # Market price & financials
                market_price = round(
                    cinfo["Base_Price_Per_Ton_USD"] * year_price_trend * random.uniform(0.94, 1.08), 2
                )
                revenue = round(actual_prod * market_price, 2)
                net_profit = round(revenue - total_cost, 2)

                achievement_pct = actual_prod / planned_prod if planned_prod > 0 else 0
                if achievement_pct >= 1.02:
                    status = "Exceeded"
                elif achievement_pct >= 0.94:
                    status = "On Track"
                else:
                    status = "Below Target"

                rows.append(
                    {
                        "Plan_ID": f"PLN-{plan_counter:04d}",
                        "Year": year,
                        "Season_ID": season_id,
                        "Region_ID": region_id,
                        "Crop_ID": crop_id,
                        "Planned_Area_Ha": planned_area,
                        "Actual_Area_Ha": actual_area,
                        "Planned_Yield_Ton_Ha": planned_yield,
                        "Actual_Yield_Ton_Ha": actual_yield,
                        "Planned_Production_Tons": planned_prod,
                        "Actual_Production_Tons": actual_prod,
                        "Seed_Cost_USD": seed_cost,
                        "Fertilizer_Cost_USD": fert_cost,
                        "Irrigation_Cost_USD": irrig_cost,
                        "Labor_Cost_USD": labor_cost,
                        "Total_Input_Cost_USD": total_cost,
                        "Water_Used_Cubic_M": water_used_m3,
                        "Rainfall_mm": rainfall,
                        "Avg_Temp_C": avg_temp,
                        "Market_Price_USD_Ton": market_price,
                        "Revenue_USD": revenue,
                        "Net_Profit_USD": net_profit,
                        "Plan_Status": status,
                    }
                )
                plan_counter += 1

fact_df = pd.DataFrame(rows)

# Save CSVs
dim_crops.to_csv(os.path.join(DATA_DIR, "dim_crops.csv"), index=False)
dim_regions.to_csv(os.path.join(DATA_DIR, "dim_regions.csv"), index=False)
dim_seasons.to_csv(os.path.join(DATA_DIR, "dim_seasons.csv"), index=False)
fact_df.to_csv(os.path.join(DATA_DIR, "fact_crop_production.csv"), index=False)

# Print summary stats for verification
print(f"Generated {len(fact_df)} fact rows, {len(dim_crops)} crops, {len(dim_regions)} regions, {len(dim_seasons)} seasons.")
print("Null counts:", fact_df.isnull().sum().sum())
print(f"Total Planned Production (Tons): {fact_df['Planned_Production_Tons'].sum():,.1f}")
print(f"Total Actual Production (Tons): {fact_df['Actual_Production_Tons'].sum():,.1f}")
print(f"Total Actual Area (Ha): {fact_df['Actual_Area_Ha'].sum():,.1f}")
print(f"Total Input Cost (USD): {fact_df['Total_Input_Cost_USD'].sum():,.2f}")
print(f"Total Revenue (USD): {fact_df['Revenue_USD'].sum():,.2f}")
print(f"Total Net Profit (USD): {fact_df['Net_Profit_USD'].sum():,.2f}")
print("Status counts:\n", fact_df["Plan_Status"].value_counts().to_dict())
