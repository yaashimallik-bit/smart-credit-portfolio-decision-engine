"""
Executive risk dashboard for the credit portfolio.
Reads only precomputed artifacts from data/processed/ — no live MySQL
connection required, so this runs anywhere the repo is cloned.
"""
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from sklearn.metrics import roc_curve, roc_auc_score, confusion_matrix

DATA_DIR = r"C:\Users\yaash\OneDrive\ドキュメント\Smart-Credit-Portfolio-Decision-Engine\data\processed"

st.set_page_config(page_title="Credit Portfolio Risk Dashboard", layout="wide")

# ----------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------

@st.cache_data
def load_data():
    profile = pd.read_csv(f"{DATA_DIR}/customer_risk_profile.csv")
    portfolio_scores = pd.read_csv(f"{DATA_DIR}/portfolio_scores.csv")
    decision_summary = pd.read_csv(f"{DATA_DIR}/decision_engine_summary.csv")
    impact = pd.read_csv(f"{DATA_DIR}/portfolio_impact_estimate.csv")
    model_comparison = pd.read_csv(f"{DATA_DIR}/model_comparison.csv")
    test_predictions = pd.read_csv(f"{DATA_DIR}/test_predictions.csv")
    feature_importance = pd.read_csv(f"{DATA_DIR}/feature_importance.csv")
    tier_calibration = pd.read_csv(f"{DATA_DIR}/risk_tier_calibration_holdout.csv")
    bill_trend = pd.read_csv(f"{DATA_DIR}/monthly_bill_trend.csv")
    payment_trend = pd.read_csv(f"{DATA_DIR}/monthly_payment_trend.csv")
    return (profile, portfolio_scores, decision_summary, impact, model_comparison,
            test_predictions, feature_importance, tier_calibration, bill_trend, payment_trend)

(profile, portfolio_scores, decision_summary, impact, model_comparison,
 test_predictions, feature_importance, tier_calibration, bill_trend, payment_trend) = load_data()

TIER_ORDER = ["Low", "Medium", "High", "Critical"]
TIER_COLORS = {"Low": "#378ADD", "Medium": "#E8A33D", "High": "#DD8A5C", "Critical": "#DD5C5C"}

EDUCATION_LABELS = {1: "Graduate school", 2: "University", 3: "High school"}
MARITAL_LABELS = {1: "Married", 2: "Single"}

profile["education_label"] = profile["education"].map(EDUCATION_LABELS).fillna("Other/unknown")
profile["marital_label"] = profile["marital_status"].map(MARITAL_LABELS).fillna("Other")
profile["age_group"] = pd.cut(
    profile["age"], bins=[0, 29, 39, 49, 59, 120],
    labels=["Under 30", "30-39", "40-49", "50-59", "60+"]
)

# ----------------------------------------------------------------------
# Navigation
# ----------------------------------------------------------------------

st.title("Credit Portfolio Risk Dashboard")
st.caption(
    "Data: 30,000-customer credit portfolio. Model: Random Forest "
    f"(ROC-AUC {model_comparison.set_index('model').loc['Random Forest', 'roc_auc']:.3f})."
)

tab1, tab2, tab3, tab4 = st.tabs(
    ["1 — Portfolio Overview", "2 — Customer Behavior", "3 — Predictive Analytics", "4 — Decision Engine"]
)

# ========================================================================
# PAGE 1 — PORTFOLIO OVERVIEW
# ========================================================================
with tab1:
    st.header("Portfolio overview")

    high_risk = (portfolio_scores["risk_tier"] == "High").sum()
    critical_risk = (portfolio_scores["risk_tier"] == "Critical").sum()

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Portfolio size", f"{len(profile):,}")
    c2.metric("Total exposure", f"₹{profile['credit_limit'].sum()/1e7:,.1f} Cr")
    c3.metric("Avg credit limit", f"₹{profile['credit_limit'].mean():,.0f}")
    c4.metric("Portfolio default rate", f"{profile['default_next_month'].mean()*100:.2f}%")
    c5.metric("High risk customers", f"{high_risk:,}")
    c6.metric("Critical risk customers", f"{critical_risk:,}")

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        tier_counts = (
            portfolio_scores["risk_tier"].value_counts().reindex(TIER_ORDER).reset_index()
        )
        tier_counts.columns = ["risk_tier", "customers"]
        fig = px.bar(
            tier_counts, x="risk_tier", y="customers", color="risk_tier",
            color_discrete_map=TIER_COLORS, title="Risk distribution (full portfolio)",
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.histogram(
            profile, x="credit_limit", nbins=50, title="Credit limit distribution"
        )
        st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        by_age = profile.groupby("age_group", observed=True)["default_next_month"].mean().mul(100).reset_index()
        fig = px.bar(by_age, x="age_group", y="default_next_month", title="Default rate by age group")
        fig.update_yaxes(title="Default rate (%)")
        st.plotly_chart(fig, use_container_width=True)

    with col4:
        by_edu = profile.groupby("education_label")["default_next_month"].mean().mul(100).reset_index()
        by_edu = by_edu.sort_values("default_next_month", ascending=False)
        fig = px.bar(by_edu, x="education_label", y="default_next_month", title="Default rate by education")
        fig.update_yaxes(title="Default rate (%)")
        st.plotly_chart(fig, use_container_width=True)

    fig = px.pie(
        profile, names="marital_label", title="Portfolio composition (marital status)", hole=0.4
    )
    st.plotly_chart(fig, use_container_width=True)


# ========================================================================
# PAGE 2 — CUSTOMER BEHAVIOR
# ========================================================================
with tab2:
    st.header("Customer behavior")

    def clipped_hist(col, title, pct=(0.01, 0.99)):
        lo, hi = profile[col].quantile(list(pct))
        clipped = profile[col].clip(lo, hi)
        fig = px.histogram(clipped, nbins=50, title=title)
        fig.update_layout(showlegend=False, xaxis_title=col)
        return fig

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(clipped_hist("credit_utilization", "Credit utilization"), use_container_width=True)
    with col2:
        st.plotly_chart(clipped_hist("payment_ratio", "Payment ratio"), use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        st.plotly_chart(clipped_hist("outstanding_balance", "Outstanding balance"), use_container_width=True)
    with col4:
        delinq_counts = profile["max_delinquency"].value_counts().sort_index().reset_index()
        delinq_counts.columns = ["max_delinquency", "customers"]
        fig = px.bar(delinq_counts, x="max_delinquency", y="customers", title="Max delinquency distribution")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.caption("Month 1 = September (most recent) → Month 6 = April (oldest) in the source data, "
               "shown here in chronological order (April → September) for readability.")

    month_names = {1: "Sep", 2: "Aug", 3: "Jul", 4: "Jun", 5: "May", 6: "Apr"}

    col5, col6 = st.columns(2)
    with col5:
        bt = bill_trend.copy()
        bt["month_name"] = bt["statement_month"].map(month_names)
        bt = bt.sort_values("statement_month", ascending=False)  # chronological: Apr -> Sep
        fig = px.line(bt, x="month_name", y="avg_bill_amount", markers=True, title="Monthly bill trend (portfolio average)")
        st.plotly_chart(fig, use_container_width=True)

    with col6:
        pt = payment_trend.copy()
        pt["month_name"] = pt["payment_month"].map(month_names)
        pt = pt.sort_values("payment_month", ascending=False)
        fig = px.line(pt, x="month_name", y="avg_payment_amount", markers=True, title="Monthly payment trend (portfolio average)")
        st.plotly_chart(fig, use_container_width=True)


# ========================================================================
# PAGE 3 — PREDICTIVE ANALYTICS
# ========================================================================
with tab3:
    st.header("Predictive analytics")
    st.caption("All metrics on this page are computed on the 6,000-customer held-out test set — "
               "customers the model never trained on.")

    st.dataframe(model_comparison.set_index("model").style.format("{:.4f}"), use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        fig = go.Figure()
        proba_cols = [c for c in test_predictions.columns if c.startswith("proba_")]
        for col in proba_cols:
            fpr, tpr, _ = roc_curve(test_predictions["actual_default"], test_predictions[col])
            auc = roc_auc_score(test_predictions["actual_default"], test_predictions[col])
            name = col.replace("proba_", "").replace("_", " ").title()
            fig.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", name=f"{name} (AUC={auc:.3f})"))
        fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(dash="dash", color="gray"), name="Random"))
        fig.update_layout(title="ROC curves", xaxis_title="False positive rate", yaxis_title="True positive rate")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        y_pred = (test_predictions["proba_random_forest"] >= 0.5).astype(int)
        cm = confusion_matrix(test_predictions["actual_default"], y_pred)
        fig = px.imshow(
            cm, text_auto=True, color_continuous_scale="Blues",
            x=["Predicted: No default", "Predicted: Default"],
            y=["Actual: No default", "Actual: Default"],
            title="Confusion matrix — Random Forest (deployed model)",
        )
        st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        top_features = feature_importance.sort_values("importance", ascending=True).tail(10)
        fig = px.bar(top_features, x="importance", y="feature", orientation="h", title="Feature importance — Random Forest")
        st.plotly_chart(fig, use_container_width=True)

    with col4:
        tc = tier_calibration.copy()
        tc["risk_tier"] = pd.Categorical(tc["risk_tier"], categories=TIER_ORDER, ordered=True)
        tc = tc.sort_values("risk_tier")
        fig = px.bar(
            tc, x="risk_tier", y="actual_default_rate_pct", color="risk_tier",
            color_discrete_map=TIER_COLORS,
            title="Risk tier calibration (held-out test set)",
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="Actual default rate (%)")
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Actual default rate climbs monotonically with tier on data the model never saw — "
                   "confirms the tiers mean what they claim to mean.")


# ========================================================================
# PAGE 4 — DECISION ENGINE
# ========================================================================
with tab4:
    st.header("Decision engine")
    st.caption("Scored against the full current 30,000-customer portfolio — this is what a production "
               "scoring job would run monthly.")

    display = decision_summary.copy()
    display["risk_tier"] = pd.Categorical(display["risk_tier"], categories=TIER_ORDER, ordered=True)
    display = display.sort_values("risk_tier")
    display = display.rename(columns={
        "risk_tier": "Risk tier", "recommended_action": "Recommended action",
        "customers": "Customers", "actual_default_rate": "Actual default rate (%)",
        "pct_of_portfolio": "% of portfolio",
    })
    st.dataframe(
        display[["Risk tier", "Customers", "% of portfolio", "Actual default rate (%)", "Recommended action"]]
        .set_index("Risk tier"),
        use_container_width=True,
    )
    st.caption("Note: unlike the held-out calibration on Page 3, this table scores the full portfolio "
               "including customers the model trained on — actual default rates here run slightly "
               "optimistic versus true out-of-sample performance.")

    st.markdown("---")
    st.subheader("Expected portfolio impact (illustrative scenario)")
    st.caption("Assumes a 15% relative reduction in default probability from manual review / collections "
               "outreach — a scenario estimate, not a measured causal effect (this dataset has no "
               "intervention A/B test to calibrate against).")

    imp = impact.copy()
    imp["risk_tier"] = pd.Categorical(imp["risk_tier"], categories=TIER_ORDER, ordered=True)
    imp = imp.sort_values("risk_tier")

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(
            imp, x="risk_tier", y="exposure_at_risk", color="risk_tier",
            color_discrete_map=TIER_COLORS, title="Exposure at risk by tier",
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="Credit exposure (₹)")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(
            imp, x="risk_tier", y="expected_loss_avoided", color="risk_tier",
            color_discrete_map=TIER_COLORS, title="Estimated loss avoided by tier (illustrative)",
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="₹")
        st.plotly_chart(fig, use_container_width=True)

    total_avoided = imp["expected_loss_avoided"].sum()
    st.metric("Total estimated loss avoided across High + Critical intervention (illustrative)",
              f"₹{total_avoided/1e7:,.2f} Cr")
