import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import time

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Tesla Supply Chain Commander", layout="wide")

# --- GAME CONSTANTS ---
TARGET_PROFIT = 150_000_000  # $150M target over 12 periods
MAX_RISK_TOLERANCE = 80      # Risk score above this triggers disasters

# Costs (Scaled for 12 periods)
BUY_PRICE_BASE = 850         # Supplier Base Price
MAKE_FIXED_COST = 2_500_000  # Period Fixed Cost for Factory (Scaled down from 30M)
CAPACITY_STEP = 10_000       # How much capacity 1 factory unit adds per period
EXPANSION_COST = 2_000_000   # Cost to add capacity mid-game
MISSED_SALE_PENALTY = 2000   # Cost per unit of unfulfilled demand
INVENTORY_COST = 50          # Cost to hold excess seats per unit

# --- INITIALIZE STATE ---
if 'period' not in st.session_state:
    st.session_state.period = 1
    st.session_state.cash = 0
    st.session_state.risk_score = 20 # Starts low
    st.session_state.history = []
    st.session_state.game_over = False
    st.session_state.factory_capacity = 0 # Starts with 0 in-house capacity
    st.session_state.supplier_relationship = "Neutral"
    st.session_state.make_var_cost = 600  # Moved to session_state so penalties persist

# --- HELPER FUNCTIONS ---
def reset_game():
    st.session_state.period = 1
    st.session_state.cash = 0
    st.session_state.risk_score = 20
    st.session_state.history = []
    st.session_state.game_over = False
    st.session_state.factory_capacity = 0
    st.session_state.supplier_relationship = "Neutral"
    st.session_state.make_var_cost = 600

def calculate_risk(sourcing_mix, supplier_rel):
    # Risk calculation based on dependency
    # sourcing_mix = % of volume outsourced (0.0 to 1.0)
    
    base_risk = 20
    outsource_risk = sourcing_mix * 50  # High outsourcing = High supply chain risk
    make_risk = (1 - sourcing_mix) * 30 # High internal make = High operational/strike risk
    
    # Relationship modifier
    rel_mod = 0
    if supplier_rel == "Strained": rel_mod = 20
    if supplier_rel == "Strategic Partner": rel_mod = -10
    
    total_risk = base_risk + outsource_risk + make_risk + rel_mod
    return min(100, max(0, total_risk))

# --- SIDEBAR: HUD ---
st.sidebar.title("🏭 Command Center")
st.sidebar.markdown(f"**Period:** {st.session_state.period} / 12")

# Metric Styling
risk_color = "red" if st.session_state.risk_score > 70 else "green"
st.sidebar.metric("Cumulative Net Profit", f"${st.session_state.cash/1e6:,.1f} M")
st.sidebar.metric("Current Risk Score (0-100)", f"{st.session_state.risk_score}", delta_color="inverse")

st.sidebar.markdown("---")
st.sidebar.write("**Current Assets:**")
st.sidebar.write(f"🏭 In-House Capacity: **{st.session_state.factory_capacity:,.0f} units/period**")
st.sidebar.write(f"🤝 Supplier Status: **{st.session_state.supplier_relationship}**")

if st.sidebar.button("🔄 Reset Simulation"):
    reset_game()
    st.rerun()

# --- MAIN GAME LOOP ---
st.title("⚡ Tesla Supply Chain Simulation: The Hard Mode")
st.markdown("""
**Mission:** Maximize Net Profit while keeping Risk below 80 over 12 periods.
**The Catch:** Demand is uncertain. Suppliers are volatile. Fixed costs kill you if volume drops.
""")

if st.session_state.game_over:
    # Final Score Calculation
    profit_score = min(100, max(0, (st.session_state.cash / TARGET_PROFIT) * 100))
    avg_risk = np.mean([x['risk'] for x in st.session_state.history])
    risk_bonus = max(0, 80 - avg_risk) # Bonus for keeping risk low
    
    final_score = (profit_score * 0.7) + (risk_bonus * 0.3)
    
    st.markdown("---")
    st.subheader("🏁 Game Over: Report Card")
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Final Profitability", f"{profit_score:.1f}/100")
    col2.metric("Risk Management", f"{risk_bonus:.1f}/30")
    col3.metric("🏆 TOTAL SCORE", f"{final_score:.0f}/100")
    
    if final_score > 85:
        st.success("🌟 Supply Chain Legend! You balanced growth and security perfectly.")
    elif final_score > 50:
        st.warning("⚠️ Average Performance. You survived, but left money (or safety) on the table.")
    else:
        st.error("❌ Failed. You either went broke or let risk spiral out of control.")
        
    # Charts
    hist_df = pd.DataFrame(st.session_state.history)
    st.line_chart(hist_df.set_index("period")[["profit_cumulative"]])
    
else:
    # --- TURN LOGIC ---
    
    # 1. Forecast Generation (12 periods of demand curve)
    base_forecast = [0, 20000, 25000, 30000, 35000, 40000, 45000, 50000, 55000, 60000, 65000, 70000, 75000] 
    forecast_vol = base_forecast[st.session_state.period]
    
    # Display Context
    st.info(f"📅 **Period {st.session_state.period} Planning Phase**")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("📊 Market Forecast")
        st.metric("Projected Demand", f"{forecast_vol:,} units", help="Actual demand may vary by ±20%")
        st.write("---")
        st.write("**Cost Structure:**")
        st.write(f"- Buy Price: ${BUY_PRICE_BASE}/unit")
        st.write(f"- Make Var Cost: ${st.session_state.make_var_cost}/unit")
        st.write(f"- Make Fixed Cost: ${MAKE_FIXED_COST/1e6}M/period")
    
    with col2:
        st.subheader("🛠️ Strategic Decisions")
        
        with st.form("decision_form"):
            # Decision 1: Capacity Investment
            expand_cap = st.radio("🏭 In-House Production Capacity:", 
                                  ["No Change", f"Expand (+{CAPACITY_STEP} units) - Costs ${EXPANSION_COST/1e6}M", f"Divest (-{CAPACITY_STEP} units)"],
                                  index=0)
            
            # Decision 2: Sourcing Strategy
            sourcing_split = st.slider("⚖️ Allocation: % Sourced from Supplier (Buy)", 0, 100, 50, 
                                       help="0% = 100% In-House (Make). 100% = All Outsourced.")
            
            # Decision 3: Relationship Investment
            rel_invest = st.checkbox("🤝 Invest in Supplier Partnership ($2M)", 
                                     help="Reduces risk of Buy price spikes, but costs cash now.")
            
            submit = st.form_submit_button("🚀 Execute Period Strategy")
    
    if submit:
        # --- PROCESSING ENGINE ---
        
        # 1. Update Capacity
        if "Expand" in expand_cap:
            st.session_state.factory_capacity += CAPACITY_STEP
            capex = EXPANSION_COST
            cap_msg = "Factory Expanded."
        elif "Divest" in expand_cap:
            st.session_state.factory_capacity = max(0, st.session_state.factory_capacity - CAPACITY_STEP)
            capex = 0 # No refund for divesting in this sim
            cap_msg = "Factory Downsized."
        else:
            capex = 0
            cap_msg = "Capacity Unchanged."
            
        if rel_invest:
            st.session_state.supplier_relationship = "Strategic Partner"
            rel_cost = 2_000_000
        else:
            st.session_state.supplier_relationship = "Neutral"
            rel_cost = 0

        # 2. Simulate Actual Demand (Uncertainty)
        variance = np.random.uniform(0.85, 1.25) # -15% to +25%
        actual_demand = int(forecast_vol * variance)
        
        # 3. Calculate Volumes
        planned_buy_vol = int(actual_demand * (sourcing_split / 100))
        planned_make_vol = int(actual_demand * ((100 - sourcing_split) / 100))
        
        # Check Capacity Constraints (The "Make" Trap)
        if planned_make_vol > st.session_state.factory_capacity:
            # You planned to make it, but you don't have the factory!
            # Forced to Spot Buy the difference at a premium
            overflow = planned_make_vol - st.session_state.factory_capacity
            actual_make_vol = st.session_state.factory_capacity
            emergency_buy_vol = overflow
            emergency_premium = 1.5 # 50% penalty
        else:
            actual_make_vol = planned_make_vol
            emergency_buy_vol = 0
            emergency_premium = 1.0

        total_buy_vol = planned_buy_vol + emergency_buy_vol

        # 4. Generate Random Events (The "Risk" Engine)
        current_risk = calculate_risk(sourcing_split/100, st.session_state.supplier_relationship)
        event_msg = "Market is stable."
        price_modifier = 1.0
        
        # Roll for disaster based on risk score
        dice_roll = np.random.randint(0, 100)
        
        if dice_roll < (current_risk / 2): # Higher risk = Higher chance of bad event
            event_type = np.random.choice(["Strike", "Tariff", "QualityFail"])
            
            if event_type == "Strike" and sourcing_split > 50:
                price_modifier = 1.4
                event_msg = "🔥 EVENT: Supplier Strike! Buy prices spiked 40%."
            elif event_type == "Tariff" and sourcing_split > 20:
                price_modifier = 1.2
                event_msg = "🛑 EVENT: New Import Tariffs. Buy prices up 20%."
            elif event_type == "QualityFail" and st.session_state.factory_capacity > 0:
                event_msg = "⚠️ EVENT: Internal Quality Issues. Factory yield dropped."
                # Internal costs spike and persist
                st.session_state.make_var_cost += 100 

        # 5. Financial Calculation
        revenue = actual_demand * 1500 # Assumed allocated revenue per seat unit
        
        # Costs
        cost_make_fixed = MAKE_FIXED_COST if st.session_state.factory_capacity > 0 else 0
        cost_make_var = actual_make_vol * st.session_state.make_var_cost
        
        avg_buy_price = BUY_PRICE_BASE * price_modifier
        if st.session_state.supplier_relationship == "Strategic Partner":
            avg_buy_price *= 0.95 # 5% discount for partners
            
        cost_buy_normal = planned_buy_vol * avg_buy_price
        cost_buy_emerg = emergency_buy_vol * (BUY_PRICE_BASE * 1.5) # Penalty rate
        
        total_costs = cost_make_fixed + cost_make_var + cost_buy_normal + cost_buy_emerg + capex + rel_cost
        
        net_profit = revenue - total_costs
        st.session_state.cash += net_profit
        st.session_state.risk_score = current_risk
        
        # 6. Log History
        st.session_state.history.append({
            "period": st.session_state.period,
            "demand": actual_demand,
            "profit_period": net_profit,
            "profit_cumulative": st.session_state.cash,
            "risk": current_risk,
            "event": event_msg
        })
        
        # 7. Advance Turn
        st.session_state.period += 1
        if st.session_state.period > 12:
            st.session_state.game_over = True
            
        st.rerun()

    # --- SHOW PREVIOUS PERIOD RESULTS ---
    if st.session_state.history:
        last_turn = st.session_state.history[-1]
        st.markdown("---")
        st.subheader(f"📉 Period {last_turn['period']} Results")
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Actual Demand", f"{last_turn['demand']:,}", delta=f"{last_turn['demand'] - base_forecast[last_turn['period']]} vs Forecast")
        c2.metric("Period Net Profit", f"${last_turn['profit_period']/1e6:,.1f}M")
        c3.metric("Risk Level", f"{last_turn['risk']}", delta_color="inverse")
        c4.error(last_turn['event'])
        
        if last_turn['profit_period'] < 0:
            st.warning("💸 You lost money this period! Watch your Fixed Costs.")
