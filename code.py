import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Tesla Supply Chain Commander: HARD MODE", layout="wide")

# --- GAME CONSTANTS (HARD MODE TWEAKS) ---
TARGET_PROFIT = 100_000_000  # Lowered target, but much harder to reach
MAX_RISK_TOLERANCE = 80

# Costs 
BUY_PRICE_BASE = 950         # Increased (was 850)
MAKE_FIXED_COST = 3_500_000  # Increased Fixed Cost (was 2.5M)
CAPACITY_STEP = 10_000       
EXPANSION_COST = 3_000_000   # Increased CapEx (was 2M)
MISSED_SALE_PENALTY = 1000   # NEW: Punishes under-producing
INVENTORY_COST = 200         # NEW: Punishes over-producing
REVENUE_PER_UNIT = 1500

# --- INITIALIZE STATE ---
if 'period' not in st.session_state:
    st.session_state.period = 1
    st.session_state.cash = 20_000_000 # Start with some cash buffer to survive early hits
    st.session_state.risk_score = 20 
    st.session_state.history = []
    st.session_state.game_over = False
    st.session_state.factory_capacity = 20000 # Start with a small factory
    st.session_state.supplier_relationship = "Neutral"
    st.session_state.make_var_cost = 700  # Increased (was 600)

# --- HELPER FUNCTIONS ---
def reset_game():
    st.session_state.period = 1
    st.session_state.cash = 20_000_000
    st.session_state.risk_score = 20
    st.session_state.history = []
    st.session_state.game_over = False
    st.session_state.factory_capacity = 20000
    st.session_state.supplier_relationship = "Neutral"
    st.session_state.make_var_cost = 700

def calculate_risk(sourcing_mix, supplier_rel):
    base_risk = 20
    outsource_risk = sourcing_mix * 50  
    make_risk = (1 - sourcing_mix) * 30 
    
    rel_mod = 0
    if supplier_rel == "Strained": rel_mod = 25
    if supplier_rel == "Strategic Partner": rel_mod = -15
    
    total_risk = base_risk + outsource_risk + make_risk + rel_mod
    return min(100, max(0, total_risk))

# --- SIDEBAR: HUD ---
st.sidebar.title("🏭 Command Center")
st.sidebar.markdown(f"**Period:** {st.session_state.period} / 12")

risk_color = "red" if st.session_state.risk_score > 70 else "green"
st.sidebar.metric("Cash Reserves (Net Profit)", f"${st.session_state.cash/1e6:,.1f} M")
st.sidebar.metric("Current Risk Score (0-100)", f"{st.session_state.risk_score}", delta_color="inverse")

st.sidebar.markdown("---")
st.sidebar.write("**Current Assets:**")
st.sidebar.write(f"🏭 In-House Capacity: **{st.session_state.factory_capacity:,.0f} units/period**")
st.sidebar.write(f"🤝 Supplier Status: **{st.session_state.supplier_relationship}**")

if st.sidebar.button("🔄 Reset Simulation"):
    reset_game()
    st.rerun()

# --- MAIN GAME LOOP ---
st.title("⚡ Tesla Supply Chain: HARD MODE")
st.markdown("""
**Mission:** Reach $100M in Cash while surviving 12 periods.
**The Catch:** You must commit to production *before* you know actual demand. Over-produce and inventory costs bleed you dry. Under-produce and missed-sale penalties ruin you. Spot-buys are incredibly expensive.
""")

if st.session_state.game_over:
    profit_score = min(100, max(0, (st.session_state.cash / TARGET_PROFIT) * 100))
    avg_risk = np.mean([x['risk'] for x in st.session_state.history])
    risk_bonus = max(0, 80 - avg_risk) 
    
    final_score = (profit_score * 0.7) + (risk_bonus * 0.3)
    
    st.markdown("---")
    st.subheader("🏁 Game Over: Report Card")
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Financial Goal Met", f"{profit_score:.1f}%")
    col2.metric("Risk Management Bonus", f"{risk_bonus:.1f}/30")
    col3.metric("🏆 TOTAL SCORE", f"{final_score:.0f}/100")
    
    if st.session_state.cash < 0:
        st.error("💀 BANKRUPT. Your supply chain collapsed under its own weight.")
    elif final_score > 85:
        st.success("🌟 Supply Chain God! You survived the gauntlet.")
    elif final_score > 50:
        st.warning("⚠️ You survived, but missed the aggressive growth targets.")
    else:
        st.error("❌ Failed. You lost control of margins and risk.")
        
    hist_df = pd.DataFrame(st.session_state.history)
    st.line_chart(hist_df.set_index("period")[["profit_cumulative"]])
    
else:
    # 1. Forecast Generation
    base_forecast = [0, 20000, 25000, 30000, 35000, 40000, 45000, 50000, 55000, 60000, 65000, 70000, 75000] 
    forecast_vol = base_forecast[st.session_state.period]
    
    st.info(f"📅 **Period {st.session_state.period} Planning Phase**")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("📊 Market Forecast")
        st.metric("Projected Demand", f"{forecast_vol:,} units", help="Actual demand may vary wildly!")
        st.write("---")
        st.write("**Cost Structure:**")
        st.write(f"🟢 **Revenue:** ${REVENUE_PER_UNIT}/unit")
        st.write(f"🔴 **Buy Price:** ${BUY_PRICE_BASE}/unit")
        st.write(f"🔴 **Make Var Cost:** ${st.session_state.make_var_cost}/unit")
        st.write(f"🔴 **Make Fixed Cost:** ${MAKE_FIXED_COST/1e6}M/period")
        st.write(f"⚠️ **Inventory Cost:** ${INVENTORY_COST}/unit")
        st.write(f"⚠️ **Missed Sale Penalty:** ${MISSED_SALE_PENALTY}/unit")
    
    with col2:
        st.subheader("🛠️ Strategic Decisions")
        
        with st.form("decision_form"):
            # HARD MODE: Player must commit to a volume
            target_production = st.number_input("🎯 Target Production Volume (Commitment)", 
                                                min_value=0, max_value=150000, value=forecast_vol, step=5000,
                                                help="How many units will you build/buy before knowing true demand?")
            
            expand_cap = st.radio("🏭 In-House Production Capacity:", 
                                  ["No Change", f"Expand (+{CAPACITY_STEP} units) - Costs ${EXPANSION_COST/1e6}M", f"Divest (-{CAPACITY_STEP} units)"],
                                  index=0)
            
            sourcing_split = st.slider("⚖️ Allocation: % Sourced from Supplier (Buy)", 0, 100, 50, 
                                       help="Applied to your Target Production Volume.")
            
            rel_invest = st.checkbox("🤝 Invest in Supplier Partnership ($2.5M)", 
                                     help="Reduces risk and provides a 5% discount on Buy prices.")
            
            submit = st.form_submit_button("🚀 Execute Period Strategy")
    
    if submit:
        # 1. Update Capacity
        if "Expand" in expand_cap:
            st.session_state.factory_capacity += CAPACITY_STEP
            capex = EXPANSION_COST
        elif "Divest" in expand_cap:
            st.session_state.factory_capacity = max(0, st.session_state.factory_capacity - CAPACITY_STEP)
            capex = 0 
        else:
            capex = 0
            
        if rel_invest:
            st.session_state.supplier_relationship = "Strategic Partner"
            rel_cost = 2_500_000
        else:
            st.session_state.supplier_relationship = "Neutral"
            rel_cost = 0

        # 2. Hard Mode Demand Simulation (Higher volatility)
        variance = np.random.uniform(0.70, 1.35) # -30% to +35% (Much harder to guess)
        actual_demand = int(forecast_vol * variance)
        
        # 3. Calculate COMMITTED Volumes (Not based on actual demand anymore)
        planned_buy_vol = int(target_production * (sourcing_split / 100))
        planned_make_vol = int(target_production * ((100 - sourcing_split) / 100))
        
        # Capacity Check
        if planned_make_vol > st.session_state.factory_capacity:
            overflow = planned_make_vol - st.session_state.factory_capacity
            actual_make_vol = st.session_state.factory_capacity
            emergency_buy_vol = overflow
            emergency_premium = 2.0 # 100% penalty. Spot buys ruin your margin.
        else:
            actual_make_vol = planned_make_vol
            emergency_buy_vol = 0
            emergency_premium = 1.0

        total_units_acquired = planned_buy_vol + emergency_buy_vol + actual_make_vol

        # 4. Generate Random Events (Higher Trigger Chance)
        current_risk = calculate_risk(sourcing_split/100, st.session_state.supplier_relationship)
        event_msg = "Market is stable."
        price_modifier = 1.0
        demand_modifier = 1.0
        
        dice_roll = np.random.randint(0, 100)
        
        # Hard Mode: Risk triggers directly, no /2 dampener.
        if dice_roll < current_risk: 
            event_type = np.random.choice(["Strike", "Tariff", "QualityFail", "Recession"])
            
            if event_type == "Strike" and sourcing_split > 30:
                price_modifier = 1.5
                event_msg = "🔥 EVENT: Supplier Strike! Buy prices spiked 50%."
            elif event_type == "Tariff" and sourcing_split > 10:
                price_modifier = 1.25
                event_msg = "🛑 EVENT: New Import Tariffs. Buy prices up 25%."
            elif event_type == "QualityFail" and st.session_state.factory_capacity > 0:
                event_msg = "⚠️ EVENT: Internal Quality Issues. Factory costs permanently increased."
                st.session_state.make_var_cost += 150 
            elif event_type == "Recession":
                event_msg = "📉 EVENT: Macro Recession! Demand plummets."
                demand_modifier = 0.60 # Drops demand by 40%

        actual_demand = int(actual_demand * demand_modifier)

        # 5. Financial Calculations (Inventory vs Missed Sales)
        units_sold = min(total_units_acquired, actual_demand)
        revenue = units_sold * REVENUE_PER_UNIT
        
        # Penalties
        missed_sales_vol = max(0, actual_demand - total_units_acquired)
        excess_inventory_vol = max(0, total_units_acquired - actual_demand)
        
        penalty_costs = (missed_sales_vol * MISSED_SALE_PENALTY) + (excess_inventory_vol * INVENTORY_COST)
        
        # Standard Costs
        cost_make_fixed = MAKE_FIXED_COST if st.session_state.factory_capacity > 0 else 0
        cost_make_var = actual_make_vol * st.session_state.make_var_cost
        
        avg_buy_price = BUY_PRICE_BASE * price_modifier
        if st.session_state.supplier_relationship == "Strategic Partner":
            avg_buy_price *= 0.95 
            
        cost_buy_normal = planned_buy_vol * avg_buy_price
        cost_buy_emerg = emergency_buy_vol * (BUY_PRICE_BASE * emergency_premium) 
        
        total_costs = cost_make_fixed + cost_make_var + cost_buy_normal + cost_buy_emerg + capex + rel_cost + penalty_costs
        
        net_profit = revenue - total_costs
        st.session_state.cash += net_profit
        st.session_state.risk_score = current_risk
        
        # 6. Log History
        st.session_state.history.append({
            "period": st.session_state.period,
            "demand": actual_demand,
            "target": target_production,
            "profit_period": net_profit,
            "profit_cumulative": st.session_state.cash,
            "risk": current_risk,
            "event": event_msg,
            "missed": missed_sales_vol,
            "excess": excess_inventory_vol
        })
        
        # Check Bankruptcy
        if st.session_state.cash < -10_000_000: # Lose if you go $10M into debt
            st.session_state.game_over = True
            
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
        
        if last_turn['event'] != "Market is stable.":
            st.error(last_turn['event'])
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Target vs Actual Demand", f"{last_turn['target']:,} / {last_turn['demand']:,}", 
                  delta=f"{last_turn['demand'] - last_turn['target']} difference", delta_color="off")
        c2.metric("Period Net Profit", f"${last_turn['profit_period']/1e6:,.1f}M")
        
        if last_turn['excess'] > 0:
            c3.metric("Excess Inventory", f"{last_turn['excess']:,} units", delta=f"-${(last_turn['excess']*INVENTORY_COST)/1e6:.1f}M Cost", delta_color="inverse")
        elif last_turn['missed'] > 0:
            c3.metric("Missed Sales", f"{last_turn['missed']:,} units", delta=f"-${(last_turn['missed']*MISSED_SALE_PENALTY)/1e6:.1f}M Penalty", delta_color="inverse")
        else:
            c3.metric("Efficiency", "Perfect Match!")
            
        c4.metric("Risk Level", f"{last_turn['risk']}", delta_color="inverse")
