import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Tesla Make vs. Buy Simulator", layout="wide")

# --- TITLE & CONTEXT ---
st.title("🏭 Make vs. Buy Simulator: The Giga Texas Decision")
st.markdown("""
**Scenario:** You are the Operations Director at Tesla. You must decide whether to **Make** seat assemblies in-house 
or **Buy** them from a supplier (Magna). 
Use the **Analysis Tab** to understand the data, then test your skills in the **Simulation Challenge**.
""")

# --- SIDEBAR: INPUT PARAMETERS ---
st.sidebar.header("⚙️ Supply Chain Parameters")

st.sidebar.subheader("Option A: BUY (Outsource)")
buy_price = st.sidebar.number_input("Unit Purchase Price ($)", value=850, step=10)
logistics_risk = st.sidebar.slider("Logistics Risk Premium (%)", 0, 20, 10, help="Hidden cost of border delays/inventory")

st.sidebar.subheader("Option B: MAKE (In-House)")
fixed_cost = st.sidebar.number_input("Annual Fixed Cost ($ Millions)", value=30.0, step=1.0) * 1_000_000
variable_cost = st.sidebar.number_input("Variable Cost per Unit ($)", value=600, step=10)

st.sidebar.subheader("Production Forecast")
year_1_vol = st.sidebar.number_input("Year 1 Volume", value=80000, step=5000)
year_2_vol = st.sidebar.number_input("Year 2 Volume", value=150000, step=5000)
year_3_vol = st.sidebar.number_input("Year 3 Volume", value=250000, step=5000)

# --- CALCULATIONS ---
# Risk Adjusted Buy Price
adjusted_buy_price = buy_price * (1 + logistics_risk/100)

# Break-Even Point
# Formula: Fixed Cost / (Adjusted Buy Price - Variable Cost)
denom = adjusted_buy_price - variable_cost
if denom <= 0:
    break_even_qty = float('inf') # Impossible to break even if VC > Buy Price
else:
    break_even_qty = fixed_cost / denom

# --- TABS SETUP ---
tab1, tab2 = st.tabs(["📊 Analysis Dashboard", "🎮 Simulation Challenge"])

# ==========================================
# TAB 1: ANALYSIS DASHBOARD (The Teaching Tool)
# ==========================================
with tab1:
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Risk-Adjusted Buy Price", f"${adjusted_buy_price:,.2f}", 
                  delta=f"{logistics_risk}% Risk Adder", delta_color="inverse")
    with col2:
        st.metric("Contribution Margin (Make)", f"${denom:,.2f}", 
                  help="Savings per unit (Variable) before Fixed Costs")
    with col3:
        st.metric("⚠️ Break-Even Volume", f"{break_even_qty:,.0f} units", 
                  help="Volume needed to justify Making")

    st.markdown("---")

    # --- BREAK-EVEN CHART ---
    st.subheader("Cost Structure Visualization")
    
    # Generate data range
    max_vol = int(year_3_vol * 1.2)
    volumes = np.linspace(0, max_vol, 100)
    
    cost_buy = volumes * adjusted_buy_price
    cost_make = fixed_cost + (volumes * variable_cost)
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=volumes, y=cost_buy, mode='lines', name='Buy Option (Variable only)', line=dict(color='red')))
    fig.add_trace(go.Scatter(x=volumes, y=cost_make, mode='lines', name='Make Option (Fixed + Variable)', line=dict(color='blue')))
    
    # Add Break-Even Marker
    if break_even_qty < max_vol:
        fig.add_trace(go.Scatter(
            x=[break_even_qty], 
            y=[fixed_cost + (break_even_qty * variable_cost)],
            mode='markers+text',
            name='Break-Even Point',
            text=[f'BE: {break_even_qty:,.0f}'],
            textposition="top left",
            marker=dict(size=12, color='green')
        ))

    fig.update_layout(
        title="Total Cost Comparison: Make vs. Buy",
        xaxis_title="Production Volume (Units)",
        yaxis_title="Total Annual Cost ($)",
        template="plotly_white",
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- 3-YEAR PROJECTION TABLE ---
    st.subheader("3-Year Strategic Projection")
    
    # Calculate costs for forecasted years
    years = ['Year 1', 'Year 2', 'Year 3']
    vols = [year_1_vol, year_2_vol, year_3_vol]
    
    results = []
    for y, v in zip(years, vols):
        c_buy = v * adjusted_buy_price
        c_make = fixed_cost + (v * variable_cost)
        decision = "BUY" if c_buy < c_make else "MAKE"
        savings = abs(c_buy - c_make)
        results.append([y, f"{v:,.0f}", f"${c_buy/1e6:,.1f}M", f"${c_make/1e6:,.1f}M", decision, f"${savings/1e6:,.1f}M"])
        
    df_res = pd.DataFrame(results, columns=["Year", "Volume", "Cost to Buy", "Cost to Make", "Optimal Choice", "Potential Savings"])
    st.table(df_res)

# ==========================================
# TAB 2: SIMULATION CHALLENGE (The Game)
# ==========================================
with tab2:
    st.subheader("👨‍💼 Manager Challenge: The 3-Year Contract")
    st.markdown("""
    **The Decision:** You must commit to a strategy for the next **3 years** combined.
    External forecasts are never perfect. Actual demand may fluctuate by ±20%, and supply risks may trigger randomly.
    
    **Goal:** Minimize Total Cost over the 3-year period.
    """)
    
    col_a, col_b = st.columns(2)
    
    with col_a:
        user_choice = st.radio("Select your 3-Year Strategy:", ["Option A: BUY (Outsource)", "Option B: MAKE (Vertical Integration)"])
    
    with col_b:
        st.write(" ")
        st.write(" ")
        run_sim = st.button("🚀 Commit & Run Simulation")

    if run_sim:
        st.markdown("---")
        
        # --- SIMULATION LOGIC ---
        # 1. Randomize Volumes (Simulation of Uncertainty)
        np.random.seed() # Ensure true random
        var_factor = np.random.uniform(0.8, 1.2) # Demand fluctuates between 80% and 120% of forecast
        
        sim_vols = [v * var_factor for v in [year_1_vol, year_2_vol, year_3_vol]]
        total_vol = sum(sim_vols)
        
        # 2. Randomize Risk Event (Black Swan)
        # 20% chance of a major supply chain disruption increasing Buy price by another 15%
        risk_event = np.random.choice([True, False], p=[0.2, 0.8])
        
        sim_buy_price = adjusted_buy_price
        risk_msg = "✅ Supply Chain Stable."
        
        if risk_event:
            sim_buy_price = adjusted_buy_price * 1.15
            risk_msg = "⚠️ DISRUPTION EVENT! Supplier factory fire. Buy price spiked +15%."

        # 3. Calculate Totals
        total_cost_buy = total_vol * sim_buy_price
        total_cost_make = (fixed_cost * 3) + (total_vol * variable_cost) # Fixed cost x 3 years
        
        # 4. Determine User Performance
        user_cost = 0
        optimal_cost = min(total_cost_buy, total_cost_make)
        
        if "BUY" in user_choice:
            user_cost = total_cost_buy
            choice_str = "BUY"
        else:
            user_cost = total_cost_make
            choice_str = "MAKE"
            
        # 5. Scoring System
        # Score is based on how close you were to the optimal cost
        # Max Score = 100. Deduct percentage deviation.
        deviation = (user_cost - optimal_cost) / optimal_cost
        score = max(0, 100 - (deviation * 1000)) # Aggressive penalty for wrong choice
        if score > 99: score = 100
        
        # --- DISPLAY RESULTS ---
        st.success(f"Simulation Complete. Performance Score: {score:.0f}/100")
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Actual 3-Year Volume", f"{total_vol:,.0f}", delta=f"{(var_factor-1)*100:.1f}% vs Forecast")
        c2.metric("Your Total Cost", f"${user_cost/1e6:,.1f}M")
        c3.metric("Optimal Cost", f"${optimal_cost/1e6:,.1f}M")
        
        st.info(f"**Market Conditions:** {risk_msg}")
        
        if user_cost == optimal_cost:
            st.balloons()
            st.markdown(f"### 🏆 Excellent Decision!")
            st.write(f"You chose **{choice_str}** and it was the cheapest option. Even with market fluctuations, your strategy held up.")
        else:
            st.error(f"### ❌ Strategic Error")
            diff = user_cost - optimal_cost
            st.write(f"You chose **{choice_str}**, but the other option would have saved you **${diff/1e6:,.1f} Million**.")
            st.write("Tip: Check the Break-Even point in the Analysis tab and consider the high cumulative volume over 3 years.")
