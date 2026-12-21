import json
import pandas as pd
import numpy as np

# 1. Load datasets
orders_raw = pd.read_csv("orders.csv")
customers = pd.read_csv("customers.csv")
stores = pd.read_csv("stores.csv")
riders = pd.read_csv("riders.csv")
exp = pd.read_csv("experiment_assignment.csv")
rider_cost_hr = pd.read_csv("cost_rider_by_hour.csv")

with open("cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

gross_margin = cost_sheet["gross_margin_on_goods"]          # 0.22
packaging_cost = cost_sheet["packaging_cost_per_order"]     # 7.0
night_store_cost = cost_sheet["night_store_cost_per_store_per_night_inr"]  # 2300.0

print("=== DATA CLEANING AUDIT ===")
# Q11: Raw rows with timestamps in UTC (ends with 'Z')
is_utc = orders_raw["created_at"].astype(str).str.strip().str.endswith("Z")
q11_utc_rows = int(is_utc.sum())
print(f"Total raw rows: {len(orders_raw):,}")
print(f"Q11 - Raw rows in UTC: {q11_utc_rows:,}")

# Convert timestamps to IST (Asia/Kolkata)
ts_utc = pd.to_datetime(orders_raw.loc[is_utc, "created_at"], utc=True).dt.tz_convert("Asia/Kolkata")
ts_ist = pd.to_datetime(orders_raw.loc[~is_utc, "created_at"]).dt.tz_localize("Asia/Kolkata")

orders = orders_raw.copy()
orders["created_at_ist"] = pd.Series(index=orders.index, dtype="datetime64[ns, Asia/Kolkata]")
orders.loc[is_utc, "created_at_ist"] = ts_utc
orders.loc[~is_utc, "created_at_ist"] = ts_ist

# Q10: Duplicate order rows removed
before_dedup = len(orders)
orders = orders.drop_duplicates(subset=["order_id"], keep="first").copy()
q10_dupes_removed = before_dedup - len(orders)
print(f"Q10 - Duplicate order rows removed: {q10_dupes_removed:,}")

# Remove test orders
test_removed = int(orders["is_test"].eq(True).sum())
orders = orders[~orders["is_test"].eq(True)].copy()
print(f"Test orders removed: {test_removed:,}")

# 1. Normalize messy city names
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
orders["city"] = orders["city"].astype(str).str.strip().str.lower().map(city_map).fillna(orders["city"])

# Add analysis flags
launch_dt = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")
orders["order_date"] = orders["created_at_ist"].dt.date
orders["order_hour"] = orders["created_at_ist"].dt.hour
orders["is_night"] = orders["order_hour"].between(0, 3)  # 00:00 to 03:59:59 IST
orders["day_part"] = np.where(orders["is_night"], "Night", "Day")
orders["since_launch"] = orders["created_at_ist"] >= launch_dt

# Clean subsets
valid_orders = orders[orders["status"].isin(["DELIVERED", "REFUNDED"])].copy()
valid_orders["refund_gmv"] = np.where(valid_orders["status"] == "REFUNDED", valid_orders["gmv"].abs(),0.0)
valid_orders["gross_gmv"] = valid_orders["gmv"].abs()
delivered = orders[orders["status"] == "DELIVERED"].copy()
print("\n=== Q1: DELIVERED ORDERS (ALL 16 WEEKS) ===")
print(f"Q1 - Cleaned DELIVERED orders: {len(delivered):,}")

del_sl = delivered[delivered["since_launch"]].copy()
val_sl = valid_orders[valid_orders["since_launch"]].copy()

print("\n=== Q2: NET GMV BY CITY SINCE LAUNCH (RANKED) ===")
q2 = val_sl.groupby("city").agg(gmv=("gmv", "sum"), refunds=("refund_gmv", "sum"))
q2["net_gmv"] = q2["gmv"] - q2["refunds"]
print(q2.sort_values("net_gmv", ascending=False).round(2).to_string())

print("\n=== Q3: SHARE OF ORDERS SINCE LAUNCH THAT ARE NIGHT (%) ===")
print(f"Q3 - Night share (DELIVERED): {100.0 * del_sl['is_night'].mean():.2f}%")

print("\n=== Q4: AOV (GMV) NIGHT VS DAY SINCE LAUNCH ===")
print(del_sl.groupby("day_part")["gmv"].mean().round(2).to_string())

print("\n=== Q5: ON-TIME % NIGHT VS DAY SINCE LAUNCH ===")
del_sl["on_time"] = del_sl["delivered_minutes"] <= del_sl["promised_minutes"]
print((100.0 * del_sl.groupby("day_part")["on_time"].mean()).round(2).to_string())

# === Q6 & Q7: CONTRIBUTION MARGIN ===
del_sl = del_sl.merge(rider_cost_hr, left_on="order_hour", right_on="hour", how="left")
del_sl["net_revenue"] = gross_margin * (del_sl["gmv"] - del_sl["discount"]) + del_sl["delivery_fee"]
del_sl["cm_before_store"] = del_sl["net_revenue"] - del_sl["rider_cost_per_order"] - packaging_cost

# Build full DATE x NIGHT-ENABLED STORE spine (includes 0-order nights!)
max_date = orders["order_date"].max()
all_dates = pd.date_range(start=launch_dt.date(), end=max_date, freq="D").date
night_stores = stores[stores["night_enabled"].eq(True)].copy()
total_nights = len(all_dates)
total_night_store_cost = len(night_stores) * total_nights * night_store_cost

print(f"\n=== Q6: CONTRIBUTION MARGIN PER ORDER SINCE LAUNCH ({total_nights} nights, {len(night_stores)} night stores) ===")
cm_summary = del_sl.groupby("day_part").agg(
    orders=("order_id", "count"),
    cm_before_store=("cm_before_store", "sum")
)
cm_summary["store_cost"] = [total_night_store_cost if dp == "Night" else 0.0 for dp in cm_summary.index]
cm_summary["cm_per_order"] = (cm_summary["cm_before_store"] - cm_summary["store_cost"]) / cm_summary["orders"]
print(cm_summary.round(2).to_string())

print("\n=== Q7: NIGHT CONTRIBUTION MARGIN PER ORDER BY CITY (LOWEST = WORST) ===")
city_night_stores = night_stores.groupby("city")["store_id"].nunique()
city_night_orders = del_sl[del_sl["is_night"]].groupby("city").agg(
    night_orders=("order_id", "count"),
    cm_before_store=("cm_before_store", "sum")
)
city_night_orders["city_store_cost"] = city_night_orders.index.map(city_night_stores).fillna(0) * total_nights * night_store_cost
city_night_orders["night_cm_per_order"] = (city_night_orders["cm_before_store"] - city_night_orders["city_store_cost"]) / city_night_orders["night_orders"]
print(city_night_orders.sort_values("night_cm_per_order", ascending=True).round(2).to_string())

print("\n=== Q8: NIGHT REPEAT RATE (%) ===")
night_cust = del_sl[del_sl["is_night"]].groupby("customer_id")["order_id"].nunique()
print(f"Q8 - Night repeat rate: {100.0 * (night_cust >= 2).mean():.2f}% ({(night_cust >= 2).sum():,} / {len(night_cust):,} customers)")

print("\n=== Q9: REFUND RATE (% OF GMV) NIGHT VS DAY SINCE LAUNCH ===")
q9 = val_sl.groupby("day_part").apply(lambda g: 100.0 * g["refund_gmv"].sum() / g["gmv"].sum(), include_groups=False)
print(q9.round(2).to_string())

print("\n=== Q12: EXPERIMENT (FREE DELIVERY VS CONTROL) ===")
night_orders_per_user = del_sl[del_sl["is_night"]].groupby("customer_id")["order_id"].nunique()
exp_df = exp.copy()
exp_df["night_orders"] = exp_df["customer_id"].map(night_orders_per_user).fillna(0)
exp_summary = exp_df.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    night_orders=("night_orders", "sum"),
)
exp_summary["orders_per_user"] = exp_summary["night_orders"] / exp_summary["assigned_users"]
print(exp_summary.to_string())
if "control" in exp_summary.index and "free_delivery" in exp_summary.index:
    ctrl = exp_summary.loc["control", "orders_per_user"]
    treat = exp_summary.loc["free_delivery", "orders_per_user"]
    print(f"Q12 - % Lift vs control: {100.0 * (treat - ctrl) / ctrl:.2f}%")