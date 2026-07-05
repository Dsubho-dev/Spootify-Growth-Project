import json
import os
import random
import time
from html import escape
from pathlib import Path
from typing import Any

import requests
import streamlit as st

from discovery_mvp import build_review_overview, load_reviews, run_demo, summarize_review_insights

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback if python-dotenv is not installed
    def load_dotenv() -> bool:
        return False


load_dotenv()

DATA_DIR = Path(__file__).with_name("kaggle_data")
REVIEW_FILE = Path(__file__).with_name("spotify_insights_20260704_155429.jsonl")


def load_review_context(limit: int = 30) -> str:
    rows: list[str] = []

    if REVIEW_FILE.exists():
        with REVIEW_FILE.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                text = row.get("text") or ""
                rating = row.get("rating") or ""
                source = row.get("source") or "unknown"
                if text:
                    rows.append(f"- Source: {source} | Rating: {rating} | Review: {text}")
                if len(rows) >= limit:
                    break

    if not rows:
        return "No review data available yet. Run the review pipeline first."

    return "Here are curated user reviews for the discovery engine:\n" + "\n".join(rows)


def build_chat_endpoint(raw_url: str) -> str:
    if raw_url.endswith("/api/chat"):
        return raw_url
    if raw_url.endswith("/api/generate"):
        return raw_url.replace("/api/generate", "/api/chat")
    return raw_url.rstrip("/") + "/api/chat"


def get_dynamic_review_samples(review_records: list[dict[str, Any]], count: int = 3, seed: int | None = None) -> list[dict[str, Any]]:
    sample_reviews: list[dict[str, Any]] = []
    for item in review_records:
        text = str(item.get("text") or "").strip()
        if text:
            sample_reviews.append(item)

    if not sample_reviews:
        return []

    rng = random.Random(seed)
    return rng.sample(sample_reviews, k=min(count, len(sample_reviews)))


def chat_with_ollama(prompt: str, model: str, endpoint: str, context: str) -> str:
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a senior product analyst for a music discovery product. "
                    "Use the provided review context to answer the user's question. "
                    "Be concise, structured, and grounded in the evidence from the reviews. "
                    "If relevant, mention themes like repetition, recommendation quality, discovery intent, and user frustration."
                ),
            },
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{prompt}"},
        ],
        "stream": False,
    }

    response = requests.post(endpoint, json=payload, timeout=180)
    response.raise_for_status()
    data = response.json()
    return data.get("message", {}).get("content", "").strip()


def get_tab_options() -> list[str]:
    return ["Review Overview", "Review Analysis", "Discovery MVP"]


def build_review_card_markup(source: str, text: str) -> str:
    source_name = escape(str(source or "unknown")).replace("\n", " ")
    review_text = escape(str(text or "").strip())
    if len(review_text) > 220:
        review_text = review_text[:220] + "..."

    return (
        "<div class='review-fragment-card'>"
        f"<div class='review-fragment-source'>{source_name}</div>"
        f"<div class='review-fragment-text'>“{review_text}”</div>"
        "</div>"
    )


def build_overview_theme_markup(theme: str) -> str:
    safe_theme = escape(str(theme or "No theme available yet")).replace("\n", " ")
    return (
        "<div class='review-overview-theme'>"
        "<div class='review-overview-theme-label'>Dominant theme</div>"
        f"<div class='review-overview-theme-value'>{safe_theme}</div>"
        "</div>"
    )


def render_styles() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background: linear-gradient(135deg, #f6fff9 0%, #f4fff8 45%, #eefbf1 100%);
            }
            .block-container {
                padding-top: 2rem;
                padding-bottom: 3rem;
            }
            .hero-shell {
                display: grid;
                grid-template-columns: 1.1fr 0.9fr;
                gap: 1.25rem;
                padding: 1.4rem;
                margin-bottom: 1.2rem;
                border-radius: 24px;
                border: 1px solid rgba(34, 197, 94, 0.14);
                background: rgba(255, 255, 255, 0.92);
                box-shadow: 0 16px 40px rgba(16, 185, 129, 0.08);
                backdrop-filter: blur(14px);
            }
            .topbar {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 0.7rem 0.2rem 1rem;
                margin-bottom: 0.8rem;
            }
            .topbar .brand {
                font-weight: 700;
                color: #0f172a;
                letter-spacing: 0.02em;
            }
            .topbar .pill {
                padding: 0.35rem 0.7rem;
                border-radius: 999px;
                background: #ecfdf3;
                color: #166534;
                font-size: 0.82rem;
            }
            .eyebrow {
                display: inline-block;
                margin-bottom: 0.6rem;
                padding: 0.3rem 0.7rem;
                border-radius: 999px;
                background: #dcfce7;
                color: #15803d;
                font-size: 0.8rem;
                letter-spacing: 0.12em;
                text-transform: uppercase;
                font-weight: 700;
            }
            .hero-shell h1 {
                margin: 0 0 0.7rem 0;
                font-size: 2.2rem;
                line-height: 1.2;
                color: #0f172a;
            }
            .hero-shell p {
                margin: 0 0 0.9rem 0;
                color: #475569;
                font-size: 1rem;
            }
            .hero-actions {
                display: flex;
                flex-wrap: wrap;
                gap: 0.75rem;
                margin-top: 1rem;
            }
            .hero-actions button, .hero-actions a {
                text-decoration: none;
                padding: 0.7rem 1rem;
                border-radius: 999px;
                font-weight: 600;
                transition: transform 0.2s ease;
            }
            .hero-actions button:hover, .hero-actions a:hover {
                transform: translateY(-1px);
            }
            .hero-actions .primary {
                color: #052e16;
                background: linear-gradient(135deg, #4ade80, #86efac);
            }
            .hero-actions .secondary {
                color: #166534;
                background: #f0fdf4;
                border: 1px solid rgba(34,197,94,0.16);
            }
            .hero-tags {
                display: flex;
                flex-wrap: wrap;
                gap: 0.55rem;
                margin-top: 1rem;
            }
            .hero-tags span {
                padding: 0.35rem 0.7rem;
                border-radius: 999px;
                background: #f0fdf4;
                color: #166534;
                font-size: 0.84rem;
            }
            .dashboard-card {
                padding: 1rem;
                border-radius: 20px;
                background: linear-gradient(160deg, #ffffff, #f2fdf5);
                border: 1px solid rgba(34, 197, 94, 0.14);
                min-height: 300px;
            }
            .dashboard-top {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 0.8rem;
            }
            .dashboard-top .dots {
                display: flex;
                gap: 0.35rem;
            }
            .dashboard-top .dot {
                width: 0.6rem;
                height: 0.6rem;
                background: #94a3b8;
                border-radius: 50%;
            }
            .panel-card {
                padding: 1rem;
                border-radius: 18px;
                border: 1px solid rgba(34, 197, 94, 0.12);
                background: rgba(255,255,255,0.84);
                box-shadow: inset 0 1px 0 rgba(255,255,255,0.7);
                margin-bottom: 1rem;
                transition: transform 0.2s ease, border-color 0.2s ease;
            }
            .panel-card:hover {
                transform: translateY(-2px);
                border-color: rgba(34, 197, 94, 0.28);
            }
            .stat-grid {
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 0.8rem;
                margin-bottom: 1rem;
            }
            .stat-card {
                padding: 0.9rem;
                border-radius: 16px;
                background: linear-gradient(135deg, #f0fdf4, #ecfdf3);
                border: 1px solid rgba(34, 197, 94, 0.14);
            }
            .stat-card strong {
                display: block;
                color: #14532d;
                font-size: 1.1rem;
                margin-bottom: 0.2rem;
            }
            .stat-card span {
                color: #475569;
                font-size: 0.84rem;
            }
            .panel-card h3 {
                margin-top: 0;
                color: #0f172a;
            }
            .panel-card p, .panel-card li {
                color: #475569;
            }
            .review-fragment-card {
                padding: 0.85rem 0.95rem;
                border-radius: 16px;
                background: linear-gradient(135deg, #f0fdf4 0%, #ffffff 100%);
                border: 1px solid rgba(34, 197, 94, 0.14);
                box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
                margin-bottom: 0.75rem;
            }
            .review-fragment-source {
                font-size: 0.78rem;
                font-weight: 700;
                letter-spacing: 0.12em;
                text-transform: uppercase;
                color: #15803d;
                margin-bottom: 0.35rem;
            }
            .review-fragment-text {
                color: #334155;
                line-height: 1.5;
                font-size: 0.95rem;
            }
            .review-overview-theme {
                padding: 0.95rem 1rem;
                border-radius: 16px;
                background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 100%);
                border: 1px solid rgba(148, 163, 184, 0.24);
                box-shadow: 0 12px 30px rgba(15, 23, 42, 0.16);
            }
            .review-overview-theme-label {
                font-size: 0.78rem;
                font-weight: 700;
                letter-spacing: 0.12em;
                text-transform: uppercase;
                color: #bfdbfe;
                margin-bottom: 0.35rem;
            }
            .review-overview-theme-value {
                color: #ffffff;
                font-size: 1rem;
                font-weight: 700;
                line-height: 1.45;
            }
            .tab-bar {
                display: flex;
                flex-wrap: wrap;
                gap: 0.6rem;
                margin-bottom: 1rem;
            }
            .tab-bar .stButton > button {
                border-radius: 999px;
                border: 1px solid rgba(34, 197, 94, 0.18);
                background: #f0fdf4;
                color: #166534;
                font-weight: 600;
                padding: 0.5rem 0.95rem;
            }
            .tab-bar .stButton > button:hover {
                border-color: rgba(34, 197, 94, 0.35);
                background: #dcfce7;
            }
            .tab-bar .stButton > button:focus {
                box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.16);
            }
            @media (max-width: 900px) {
                .hero-shell { grid-template-columns: 1fr; }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_review_overview_tab(review_records: list[dict[str, Any]], insights: dict[str, Any], overview: dict[str, Any]) -> None:
    st.markdown(
        f"""
        <div class="topbar">
            <div class="brand">Spotify Growth Studio</div>
            <div class="pill">AI-native product research</div>
        </div>
        <div class="hero-shell">
            <div>
                <div class="eyebrow">Review overview</div>
                <h1>See the full picture of feedback from every collected review source.</h1>
                <p>This view summarizes the combined review story across sources and gives you direct ways to explore deeper analysis or the MVP experience.</p>
                <div class="hero-actions">
                    <button class="primary">Review analysis</button>
                    <button class="secondary">Discovery MVP</button>
                </div>
                <div class="hero-tags">
                    <span>{overview['total_reviews']} reviews aggregated</span>
                    <span>{len(overview['source_breakdown'])} sources</span>
                    <span>Review-grounded</span>
                </div>
            </div>
            <div class="dashboard-card">
                <div class="dashboard-top">
                    <strong style="color:white;">Review overview</strong>
                    <div class="dots">
                        <span class="dot"></span>
                        <span class="dot"></span>
                        <span class="dot"></span>
                    </div>
                </div>
                <div style="display:grid; gap:0.7rem;">
                    <div>
                        {build_overview_theme_markup(overview['dominant_theme'])}
                    </div>
                    <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.7rem;">
                        <div style="padding:0.8rem; border-radius:14px; background:rgba(255,255,255,0.07);">
                            <div style="font-size:0.78rem; color:#cbd5e1;">Sources</div>
                            <div style="color:white; font-weight:650; margin-top:0.2rem;">{', '.join(overview['source_breakdown'].keys()) if overview['source_breakdown'] else 'No sources yet'}</div>
                        </div>
                        <div style="padding:0.8rem; border-radius:14px; background:rgba(255,255,255,0.07);">
                            <div style="font-size:0.78rem; color:#cbd5e1;">User need</div>
                            <div style="color:white; font-weight:650; margin-top:0.2rem;">{insights['user_need']}</div>
                        </div>
                    </div>
                    <div style="padding:0.8rem; border-radius:14px; background:linear-gradient(135deg, rgba(125,211,252,0.18), rgba(167,139,250,0.18)); border:1px solid rgba(255,255,255,0.12);">
                        <div style="font-size:0.8rem; color:#e2e8f0;">Key highlights</div>
                        <div style="color:white; font-weight:600; margin-top:0.2rem;">{' • '.join(overview['highlights'])}</div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("What the review corpus says")
        st.metric("Reviews aggregated", overview["total_reviews"])
        st.markdown(build_overview_theme_markup(overview["dominant_theme"]), unsafe_allow_html=True)
        st.write("**User need:**")
        st.write(insights["user_need"])
        st.write("**Highlights:**")
        for highlight in overview["highlights"]:
            st.write(f"- {highlight}")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Sample review fragments")
        if review_records:
            for item in review_records[:3]:
                source = item.get("source") or "unknown"
                text = str(item.get("text") or "").strip()
                st.markdown(build_review_card_markup(source, text), unsafe_allow_html=True)
        else:
            st.write("No review samples are available yet.")

        if st.button("Open review analysis", use_container_width=True):
            st.session_state.active_tab = "Review Analysis"
            st.rerun()

        if st.button("Open discovery MVP", use_container_width=True):
            st.session_state.active_tab = "Discovery MVP"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


def render_review_analysis_tab(model: str, raw_url: str, review_limit: int, context: str, review_records: list[dict[str, Any]]) -> None:
    st.markdown('<div class="panel-card" id="review-chat">', unsafe_allow_html=True)
    col1, col2 = st.columns([1.3, 0.7])
    with col1:
        st.subheader("Review analysis chat")
        st.caption("Ask questions about the reviews, themes, and discovery friction.")

        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])

        prompt = st.chat_input("Ask about the reviews...")
        if prompt:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.write(prompt)

            with st.chat_message("assistant"):
                st.markdown(
                    "<div class='panel-card' style='padding:0.7rem 0.8rem; background:#f0fdf4; border-color:rgba(34,197,94,0.18);'>"
                    "<strong>Thinking…</strong><br/>"
                    "The assistant is reviewing the available context."
                    "</div>",
                    unsafe_allow_html=True,
                )

                try:
                    endpoint = build_chat_endpoint(raw_url)
                    reply = chat_with_ollama(prompt, model, endpoint, context)
                except Exception as exc:
                    reply = f"Error: {exc}"

                st.write(reply)

            st.session_state.messages.append({"role": "assistant", "content": reply})

    with col2:
        st.markdown("### Reviews from sources")
        shown_reviews = get_dynamic_review_samples(review_records, count=3, seed=int(time.time()))
        if shown_reviews:
            for item in shown_reviews:
                source = item.get("source") or "unknown"
                text = str(item.get("text") or "").strip()
                st.markdown(build_review_card_markup(source, text), unsafe_allow_html=True)
        else:
            st.write("No review samples are available yet.")

        st.markdown("### Quick prompts")
        st.write("- Why do users struggle to discover new music?")
        st.write("- What are the most common frustrations with recommendations?")
        st.write("- What do users want from discovery experiences?")
    st.markdown("</div>", unsafe_allow_html=True)


def render_discovery_mvp_tab(review_records: list[dict[str, Any]]) -> None:
    st.markdown('<div class="panel-card" id="discovery-coach">', unsafe_allow_html=True)
    st.subheader("🧭 Discovery Coach MVP")
    st.caption("A conversational AI prototype that turns review evidence into a personalized plan for better music discovery.")

    with st.expander("Why this is AI-native", expanded=True):
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.write("**Why traditional systems fall short**")
            st.write("Rule-based recommenders tend to repeat familiar artists and rely heavily on past listening history, which keeps discovery shallow.")
        with col_b:
            st.write("**What AI unlocks**")
            st.write("AI can infer intent, mood, novelty, and user frustration from sparse feedback signals that older systems rarely act on.")
        with col_c:
            st.write("**How the experience changes**")
            st.write("Users can ask for a discovery goal in plain language and receive a tailored plan instead of a static playlist suggestion.")

    with st.form("discovery_plan_form"):
        user_request = st.text_input("What do you want to discover today?", value="I want upbeat indie for a road trip")
        submitted = st.form_submit_button("Generate discovery plan")

    if submitted:
        plan = run_demo(user_request, review_records)
        st.markdown("### Personalized discovery plan")
        st.write(plan["summary"])
        st.write("**Dominant insight:**", plan["insights"]["dominant_theme"])
        st.write("**User need:**", plan["insights"]["user_need"])
        st.write("**Recommended actions:**")
        for action in plan["recommended_actions"]:
            st.write(f"- {action}")
        st.info(plan["why_ai_matters"])

    st.markdown("</div>", unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(page_title="AI Review Discovery Engine", page_icon="🎧", layout="wide")
    render_styles()

    review_records = load_reviews()
    insights = summarize_review_insights(review_records)
    overview = build_review_overview(review_records)

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "active_tab" not in st.session_state:
        st.session_state.active_tab = "Review Overview"

    with st.sidebar:
        st.header("Configuration")
        st.write("This app uses the consolidated review dataset and a local Ollama model.")
        model = st.text_input("Model", value=os.getenv("OLLAMA_MODEL_NAME", "qwen3:8b"))
        raw_url = st.text_input(
            "Ollama URL",
            value=os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate"),
        )
        review_limit = st.slider("Review context count", min_value=10, max_value=100, value=30, step=10)

        if st.button("Clear chat"):
            st.session_state.messages = []

    context = load_review_context(review_limit)

    tabs = get_tab_options()
    st.markdown('<div class="tab-bar">', unsafe_allow_html=True)
    tab_cols = st.columns(len(tabs))
    for index, tab in enumerate(tabs):
        with tab_cols[index]:
            if st.button(
                tab,
                key=f"tab_{tab}",
                use_container_width=True,
                type="primary" if tab == st.session_state.active_tab else "secondary",
            ):
                st.session_state.active_tab = tab
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    selected_tab = st.session_state.active_tab if st.session_state.active_tab in tabs else tabs[0]

    if selected_tab == "Review Overview":
        render_review_overview_tab(review_records, insights, overview)
    elif selected_tab == "Review Analysis":
        render_review_analysis_tab(model, raw_url, review_limit, context, review_records)
    else:
        render_discovery_mvp_tab(review_records)


if __name__ == "__main__":
    main()

