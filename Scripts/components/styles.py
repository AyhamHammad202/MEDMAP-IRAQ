import streamlit as st


def load_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #2A2150;
            --violet: #7656B5;
            --violet-soft: #F0EBFA;
            --mint: #DFF2F0;
            --canvas: #F7F8FC;
            --line: #ECEAF4;
            --muted: #5F6678;
            --page-pad: 3rem;
        }
        html, body, [class*="css"] {
            font-family: "Segoe UI", Arial, sans-serif;
        }
        .stApp {
            background: var(--canvas);
            color: #29364D;
        }

        /* Left sidebar */
        .stAppDeployButton,
        [data-testid="stSidebarNav"] {
            display: none !important;
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        .block-container {
            max-width: 1180px;
            padding: 2.2rem var(--page-pad) 3rem;
        }
        [data-testid="stSidebar"] {
            background:
                radial-gradient(circle at 0% 0%, #E9E0FB 0%, transparent 38%),
                linear-gradient(180deg, #F6F2FD 0%, #FFFFFF 55%, #F1F8F7 100%);
            border-right: 1px solid var(--line);
            min-width: 270px;
            max-width: 270px;
        }
        [data-testid="stSidebarContent"] {
            padding: 1.2rem 1.1rem 1rem;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            margin: 0;
        }
        .brand {
            text-align: center;
            padding-bottom: 1.1rem;
            margin-bottom: 1rem;
            border-bottom: 1px solid var(--line);
        }
        .brand img {
            width: 84px;
            height: 84px;
            border-radius: 22px;
            box-shadow: 0 6px 16px rgba(118, 86, 181, 0.16);
        }
        .brand p.brand-title {
            color: var(--ink);
            font-size: 1.4rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            line-height: 1.1;
            margin-top: 0.8rem !important;
        }
        .brand p.brand-subtitle {
            color: var(--muted);
            font-size: 0.86rem;
            margin-top: 0.3rem !important;
        }
        .st-key-sidenav [data-testid="stVerticalBlock"] {
            gap: 0.35rem;
        }
        .st-key-sidenav button {
            min-height: 2.5rem;
            border-radius: 12px;
            padding: 0.35rem 0.9rem;
            justify-content: flex-start;
            gap: 0.6rem;
            font-size: 0.95rem;
            font-weight: 500;
            transition: background 0.15s ease, color 0.15s ease;
        }
        .st-key-sidenav button[data-testid="stBaseButton-secondary"] {
            color: var(--ink);
            background: transparent;
            border: 1px solid transparent;
            box-shadow: none;
        }
        .st-key-sidenav button[data-testid="stBaseButton-secondary"]:hover {
            background: var(--violet-soft);
            color: var(--violet);
            border-color: transparent;
        }
        .st-key-sidenav button[data-testid="stBaseButton-primary"] {
            color: #FFFFFF;
            background: linear-gradient(135deg, #8A6AD0, var(--violet));
            border: 0;
            box-shadow: 0 4px 10px rgba(118, 86, 181, 0.22);
        }
        .st-key-sidenav button > div {
            justify-content: flex-start;
        }
        .st-key-sidenav button:focus-visible {
            outline: 3px solid rgba(118, 86, 181, 0.45);
            outline-offset: 2px;
        }
        .st-key-sidenav button p {
            font-size: 0.95rem;
            font-weight: 500;
        }
        .st-key-sidenav [data-testid="stIconMaterial"] {
            color: inherit;
            font-size: 1.15rem;
        }
        .sidebar-footer {
            color: #7D8296;
            border-top: 1px solid var(--line);
            font-size: 0.74rem;
            line-height: 1.5;
            margin-top: 1.2rem;
            padding-top: 0.8rem;
            text-align: center;
        }

        /* Page content */
        .hero {
            border: 1px solid #EDEAF7;
            border-radius: 24px;
            padding: 3.2rem 3rem;
            background:
                radial-gradient(circle at 88% 20%, rgba(223, 242, 240, 0.95), transparent 24%),
                radial-gradient(circle at 72% 100%, rgba(229, 239, 251, 0.95), transparent 30%),
                linear-gradient(135deg, #FFFFFF 10%, #F4F1FC 58%, #DFF2F0 100%);
            box-shadow: 0 8px 28px rgba(64, 53, 104, 0.05);
        }
        .hero h1 {
            color: var(--ink);
            font-size: clamp(2.2rem, 5vw, 4.2rem);
            line-height: 1.02;
            margin: 0 0 1rem;
            max-width: 720px;
        }
        .hero p {
            color: var(--muted);
            font-size: 1.08rem;
            max-width: 680px;
            line-height: 1.7;
        }
        .eyebrow {
            color: var(--violet);
            font-weight: 800;
            font-size: 0.78rem;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }
        [data-testid="stHeading"] h1,
        [data-testid="stHeading"] h2,
        [data-testid="stHeading"] h3,
        [data-testid="stHeading"] h4 {
            color: var(--ink);
        }
        [data-testid="stVerticalBlockBorderWrapper"] > div,
        [data-testid="stMetric"],
        [data-testid="stPlotlyChart"] {
            background: #FFFFFF;
            border-radius: 16px;
            box-shadow: 0 6px 20px rgba(64, 53, 104, 0.045);
        }
        [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"] {
            color: var(--violet);
            font-size: 1.6rem;
        }
        [data-testid="stAppViewContainer"] iframe {
            border-radius: 14px;
        }
        .project-note {
            background: #FFFFFF;
            border: 1px solid var(--line);
            border-left: 4px solid var(--violet);
            border-radius: 14px;
            padding: 1.25rem 1.4rem;
            color: var(--muted);
            line-height: 1.65;
        }
        @media (max-width: 640px) {
            :root { --page-pad: 1rem; }
            .block-container { padding-top: 3.5rem; }
            .hero { padding: 1.75rem 1.3rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
