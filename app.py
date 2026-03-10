import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

st.set_page_config(page_title="Integrative Design Savings Stack (Data Centers)", layout="wide")

st.title("Integrative Design Savings Stack for Hyperscale Data Centers")
st.caption("Interactive scenario tool based on your paper/poster: end-use efficiency → passive-first cooling → liquid cooling + controls → grid flexibility → waste heat reuse.")

st.sidebar.header("Inputs")

it_mw = st.sidebar.slider("IT load (MW)", min_value=5, max_value=500, value=100, step=5)
st.sidebar.caption("IT load is the average IT power draw (already includes utilization).")

baseline_pue = st.sidebar.slider("Baseline PUE", min_value=1.05, max_value=2.20, value=1.56, step=0.01)

climate = st.sidebar.selectbox(
    "Climate archetype (affects economizer potential)",
    ["Temperate", "Cold", "Hot-dry", "Hot-humid"],
    index=0
)

econ_default = {"Cold": 0.65, "Temperate": 0.45, "Hot-dry": 0.25, "Hot-humid": 0.20}[climate]
econ_potential = st.sidebar.slider(
    "Economizer/free-cooling potential (share of cooling energy addressable)",
    0.0, 0.8, float(econ_default), 0.05
)

st.sidebar.divider()
st.sidebar.subheader("Integrative levers (apply in sequence)")

eff_it = st.sidebar.slider(
    "1) Effective IT energy reduction from workload + inference efficiency (%)",
    0, 30, 8, 1
) / 100.0

containment = st.sidebar.checkbox(
    "2) Hot/cold aisle containment (reduces cooling energy)",
    value=True
)
containment_savings = st.sidebar.slider(
    "Containment cooling reduction (%)",
    10, 35, 25, 1
) / 100.0

econ_on = st.sidebar.checkbox(
    "3) Economizers / free cooling (reduces cooling energy)",
    value=True
)
econ_savings = st.sidebar.slider(
    "Economizer cooling reduction of addressable portion (%)",
    20, 80, 60, 5
) / 100.0

liquid_share = st.sidebar.slider(
    "4) Liquid cooling adoption (% of halls)",
    0, 100, 50, 5
) / 100.0
liquid_savings = st.sidebar.slider(
    "Liquid cooling incremental cooling reduction at 100% adoption (%)",
    0, 40, 20, 1
) / 100.0

ai_controls = st.sidebar.checkbox(
    "5) Advanced/AI cooling optimization",
    value=True
)
ai_cooling_savings = st.sidebar.slider(
    "Controls cooling-energy reduction (%)",
    0, 45, 15, 1
) / 100.0

elec_best = st.sidebar.checkbox(
    "6) Best-practice electrical path (UPS/transformer losses)",
    value=True
)
elec_loss_reduction = st.sidebar.slider(
    "Electrical-loss reduction vs baseline (%)",
    0, 60, 25, 1
) / 100.0

st.sidebar.divider()
st.sidebar.subheader("Boundary expansion (outputs)")

flex_on = st.sidebar.checkbox("Grid flexibility (curtailment capability)", value=True)
curtail_hours = st.sidebar.slider("Curtailment hours/year", 0, 100, 22, 1)
curtail_frac = st.sidebar.slider("Curtailment fraction during events (%)", 0, 80, 25, 5) / 100.0

heat_on = st.sidebar.checkbox("Waste heat reuse (district heat / industrial / etc.)", value=True)
heat_capture = st.sidebar.slider("Heat capture fraction of IT heat (%)", 0, 60, 20, 5) / 100.0
heat_util = st.sidebar.slider("Heat offtake utilization (% of year)", 0, 100, 50, 5) / 100.0

st.sidebar.divider()
with st.sidebar.expander("Sources & assumptions (what this app is / is not)"):
    st.markdown(
        """
- **Baseline PUE default (1.56)**: Uptime Institute global survey average (as cited in your paper/poster).  
- **Best-in-class reference**: Google reports fleet PUE around ~1.09 and best facility ~1.04 (as cited in your paper/poster).  
- **Cooling lever ranges** (containment, economizers, controls) are treated as **scenario sliders**, not universal guarantees.  
- **Heat math** uses first principles: almost all IT electricity becomes heat; exported heat depends on capture % and utilization.  
- This tool is a **transparent scenario explorer**, not a site-specific engineering design model.
        """
    )

# ---- calculations ----
hours = 8760
it_energy_mwh_baseline = it_mw * hours
facility_energy_mwh_baseline = it_energy_mwh_baseline * baseline_pue
overhead_mwh_baseline = facility_energy_mwh_baseline - it_energy_mwh_baseline

# overhead split (transparent assumption)
cooling_share_overhead = 0.70
elec_share_overhead = 0.25
misc_share_overhead = 0.05

cooling_mwh_baseline = overhead_mwh_baseline * cooling_share_overhead
elec_mwh_baseline = overhead_mwh_baseline * elec_share_overhead
misc_mwh_baseline = overhead_mwh_baseline * misc_share_overhead

# Step 1: end-use efficiency reduces IT energy (effective)
it_energy_mwh_1 = it_energy_mwh_baseline * (1 - eff_it)

# Step 2: containment reduces cooling energy
cooling_mwh_2 = cooling_mwh_baseline * (1 - (containment_savings if containment else 0.0))

# Step 3: economizers reduce addressable share of remaining cooling
cooling_mwh_3 = cooling_mwh_2 * (1 - (econ_potential * econ_savings) if econ_on else 1.0)

# Step 4: liquid cooling reduces remaining cooling based on adoption share
cooling_mwh_4 = cooling_mwh_3 * (1 - (liquid_share * liquid_savings))

# Step 5: controls reduce remaining cooling
cooling_mwh_5 = cooling_mwh_4 * (1 - (ai_cooling_savings if ai_controls else 0.0))

# Step 6: electrical efficiency reduces losses
elec_mwh_6 = elec_mwh_baseline * (1 - (elec_loss_reduction if elec_best else 0.0))

misc_mwh_final = misc_mwh_baseline

facility_energy_mwh_final = it_energy_mwh_1 + cooling_mwh_5 + elec_mwh_6 + misc_mwh_final
final_pue = facility_energy_mwh_final / it_energy_mwh_1 if it_energy_mwh_1 > 0 else float("nan")

mwh_saved = facility_energy_mwh_baseline - facility_energy_mwh_final
pct_saved = mwh_saved / facility_energy_mwh_baseline if facility_energy_mwh_baseline > 0 else 0.0
overhead_frac_baseline = overhead_mwh_baseline / facility_energy_mwh_baseline if facility_energy_mwh_baseline > 0 else float("nan")
overhead_frac_final = (facility_energy_mwh_final - it_energy_mwh_1) / facility_energy_mwh_final if facility_energy_mwh_final > 0 else float("nan")

# grid flexibility proxy outputs
peak_reduction_mw = (it_mw * curtail_frac) if flex_on else 0.0
curtailment_mwh_shifted = (it_mw * curtail_frac * curtail_hours) if flex_on else 0.0

# waste heat export
heat_export_mwh_th = (it_mw * heat_capture * heat_util * hours) if heat_on else 0.0
heat_export_gwh_th = heat_export_mwh_th / 1000.0

# ---- KPIs ----
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Baseline PUE", f"{baseline_pue:.2f}")
k2.metric("Final implied PUE", f"{final_pue:.2f}", delta=f"{final_pue-baseline_pue:+.2f}")
k3.metric("Annual electricity saved", f"{mwh_saved:,.0f} MWh", delta=f"{pct_saved*100:.1f}%")
k4.metric("Overhead share (baseline → final)", f"{overhead_frac_baseline*100:.0f}% → {overhead_frac_final*100:.0f}%")
k5.metric("Heat exported (annual)", f"{heat_export_gwh_th:.1f} GWh-thermal")

st.divider()

left, right = st.columns([1.2, 1])

with left:
    st.subheader("Savings stack (integrative sequence)")
    steps = [
        ("Baseline facility", facility_energy_mwh_baseline),
        ("1) End-use efficiency (IT)", - (it_energy_mwh_baseline - it_energy_mwh_1)),
        ("2) Containment (cooling)", - (cooling_mwh_baseline - cooling_mwh_2)),
        ("3) Economizers (cooling)", - (cooling_mwh_2 - cooling_mwh_3)),
        ("4) Liquid cooling (cooling)", - (cooling_mwh_3 - cooling_mwh_4)),
        ("5) Controls (cooling)", - (cooling_mwh_4 - cooling_mwh_5)),
        ("6) Electrical path (losses)", - (elec_mwh_baseline - elec_mwh_6)),
        ("Final facility", facility_energy_mwh_final),
    ]
    labels = [s[0] for s in steps]
    values = [s[1] for s in steps]

    fig, ax = plt.subplots(figsize=(10, 4.6))
    x = np.arange(len(values))

    ax.bar(0, values[0])

    running = values[0]
    for i in range(1, len(values) - 1):
        v = values[i]
        bottom = running
        ax.bar(i, v, bottom=bottom, alpha=0.9)
        running += v

    ax.bar(len(values) - 1, values[-1])

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=25, ha="right")
    ax.set_ylabel("Annual electricity (MWh)")
    ax.grid(True, axis="y", alpha=0.3)
    st.pyplot(fig, clear_figure=True)

    st.caption("Lever impacts are scenario sliders; use the sidebar assumptions box when citing results.")

with right:
    st.subheader("Energy breakdown (before vs after)")

    baseline_breakdown = {
        "IT": it_energy_mwh_baseline,
        "Cooling": cooling_mwh_baseline,
        "Electrical losses": elec_mwh_baseline,
        "Misc": misc_mwh_baseline,
    }
    final_breakdown = {
        "IT": it_energy_mwh_1,
        "Cooling": cooling_mwh_5,
        "Electrical losses": elec_mwh_6,
        "Misc": misc_mwh_final,
    }
    df = pd.DataFrame({"Baseline": baseline_breakdown, "Final": final_breakdown}).T

    fig2, ax2 = plt.subplots(figsize=(8, 4.6))
    categories = list(baseline_breakdown.keys())
    baseline_vals = [baseline_breakdown[c] for c in categories]
    final_vals = [final_breakdown[c] for c in categories]

    bottoms = np.zeros(2)
    for i, c in enumerate(categories):
        vals = np.array([baseline_vals[i], final_vals[i]])
        ax2.bar([0, 1], vals, bottom=bottoms, label=c)
        bottoms += vals

    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["Baseline", "Final"])
    ax2.set_ylabel("Annual electricity (MWh)")
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=8, loc="upper right")
    st.pyplot(fig2, clear_figure=True)

    st.dataframe(df.style.format("{:,.0f}"))

    st.subheader("Grid flexibility + heat reuse outputs")
    c1, c2, c3 = st.columns(3)
    c1.metric("Peak MW reducible (proxy)", f"{peak_reduction_mw:.1f} MW")
    c2.metric("Curtailment energy shifted (proxy)", f"{curtailment_mwh_shifted:,.0f} MWh/yr")
    c3.metric("Heat exported", f"{heat_export_gwh_th:.1f} GWh-thermal/yr")

st.divider()
st.markdown(
    """
### One-line citation you can paste into your report/poster
We built an interactive scenario dashboard (Streamlit) that applies integrative design levers in sequence (end-use efficiency → passive-first cooling → liquid cooling/controls → electrical path improvements → boundary expansion via grid flexibility and waste-heat reuse) to estimate impacts on facility electricity, implied PUE, peak load, and exported thermal energy under transparent, user-adjustable assumptions.
"""
)