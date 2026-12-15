import streamlit as st


def load_css():
	st.markdown(
		"""
		<style>
		:root {
			color-scheme: dark;
			--qa-background: #1F3123;
			--qa-amber: #BE6C11;
			--qa-gold: #CFAC7F;
			--qa-border: rgba(207, 172, 127, 0.26);
			--qa-surface: rgba(207, 172, 127, 0.045);
		}

		*, *::before, *::after {
			box-sizing: border-box;
		}

		html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"],
		[data-testid="stMain"], [data-testid="stMainBlockContainer"] {
			background-color: var(--qa-background);
			color: var(--qa-gold);
			font-family: "Aptos", "Segoe UI", sans-serif;
		}

		[data-testid="stHeader"] {
			background: transparent;
		}

		[data-testid="stMainBlockContainer"], .block-container {
			max-width: 1400px;
			padding: 2rem clamp(1rem, 3vw, 2.75rem) 2.5rem;
		}

		.stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown span,
		.stText, label, [data-testid="stCaptionContainer"],
		[data-testid="stWidgetLabel"], [data-testid="stHeader"],
		[data-testid="stToolbar"] {
			color: var(--qa-gold);
		}

		a, a:visited {
			color: var(--qa-gold);
			text-decoration-color: var(--qa-amber);
		}

		a:hover {
			color: var(--qa-amber);
		}

		h1, h2, h3, h4, h5, h6 {
			color: var(--qa-gold) !important;
			font-weight: 600;
			line-height: 1.2;
		}

		p, label, [data-testid="stCaptionContainer"] {
			line-height: 1.65;
		}

		[data-testid="stCaptionContainer"] {
			opacity: 0.88;
		}

		[data-testid="stVerticalBlockBorderWrapper"] {
			border-color: var(--qa-border) !important;
			border-radius: 12px;
			background: var(--qa-surface);
			box-shadow: 0 12px 32px rgba(0, 0, 0, 0.12);
		}

		[data-testid="stButton"] button,
		[data-testid="stDownloadButton"] button {
			min-height: 2.7rem;
			border: 1px solid var(--qa-amber);
			border-radius: 9px;
			background: var(--qa-amber);
			color: var(--qa-gold);
			font-weight: 600;
			transition: transform 160ms ease, background-color 160ms ease,
				box-shadow 160ms ease;
		}

		[data-testid="stButton"] button:hover,
		[data-testid="stDownloadButton"] button:hover {
			border-color: var(--qa-amber);
			background: var(--qa-amber);
			color: var(--qa-gold);
			transform: translateY(-1px);
			box-shadow: 0 7px 18px rgba(190, 108, 17, 0.22);
		}

		[data-testid="stButton"] button:focus-visible,
		[data-testid="stDownloadButton"] button:focus-visible {
			outline: 2px solid var(--qa-gold);
			outline-offset: 2px;
		}

		[data-testid="stFormSubmitButton"] button {
			min-height: 2.7rem;
			border: 1px solid var(--qa-amber);
			border-radius: 9px;
			background: var(--qa-amber);
			color: #fff;
			font-weight: 600;
			transition: transform 160ms ease, background-color 160ms ease,
				box-shadow 160ms ease;
		}

		[data-testid="stFormSubmitButton"] button:hover {
			border-color: var(--qa-amber);
			background: #a85e0d;
			color: #fff;
			transform: translateY(-1px);
			box-shadow: 0 7px 18px rgba(190, 108, 17, 0.22);
		}

		[data-testid="stFormSubmitButton"] button:focus-visible {
			outline: 2px solid var(--qa-gold);
			outline-offset: 2px;
		}

		input, textarea,
		[data-baseweb="select"] > div, [data-baseweb="input"] > div,
		[data-testid="stDateInput"] input, [data-testid="stTimeInput"] input {
			border: 1px solid var(--qa-border) !important;
			border-radius: 9px !important;
			background: rgba(31, 49, 35, 0.88) !important;
			color: var(--qa-gold) !important;
		}

		[data-testid="stForm"] input,
		[data-testid="stForm"] textarea {
			border: 1px solid #CFAC7F !important;
			background: #fff !important;
			color: #172554 !important;
			caret-color: #172554;
		}

		[data-testid="stForm"] [data-baseweb="input"] *,
		[data-testid="stForm"] input * {
			color: #172554 !important;
		}

		[data-testid="stForm"] input::placeholder,
		[data-testid="stForm"] textarea::placeholder {
			color: #64748b !important;
		}

		input:focus, textarea:focus,
		[data-baseweb="select"] > div:focus-within {
			border-color: var(--qa-amber) !important;
			box-shadow: 0 0 0 2px rgba(190, 108, 17, 0.2) !important;
		}

		input::placeholder, textarea::placeholder {
			color: rgba(207, 172, 127, 0.58) !important;
		}

		[data-baseweb="select"] *, [data-baseweb="input"] *,
		[data-testid="stDateInput"] *, [data-testid="stTimeInput"] * {
			color: var(--qa-gold);
		}

		[data-testid="stFileUploader"] section {
			border: 1px dashed rgba(207, 172, 127, 0.55);
			border-radius: 12px;
			background: rgba(207, 172, 127, 0.035);
			padding: 1.1rem;
			transition: border-color 160ms ease, background-color 160ms ease;
		}

		[data-testid="stFileUploader"] section:hover {
			border-color: var(--qa-amber);
			background: rgba(190, 108, 17, 0.08);
		}

		[data-testid="stFileUploader"] button {
			border: 1px solid var(--qa-border);
			border-radius: 8px;
			background: var(--qa-surface);
			color: var(--qa-gold);
		}

		[data-baseweb="tab-list"], [role="tablist"] {
			gap: 0.35rem;
			border-bottom: 1px solid var(--qa-border);
			background: transparent;
		}

		[data-baseweb="tab"], [role="tab"] {
			min-height: 3.2rem;
			padding: 0.7rem 0.95rem;
			color: #CFAC7F !important;
			font-weight: 550;
			transition: background-color 160ms ease, color 160ms ease;
		}

		[data-baseweb="tab"], [data-baseweb="tab"] *,
		[role="tab"], [role="tab"] * {
			color: #CFAC7F !important;
		}

		[data-baseweb="tab"]:hover, [role="tab"]:hover {
			background: rgba(207, 172, 127, 0.06);
		}

		[data-baseweb="tab"][aria-selected="true"],
		[data-baseweb="tab"][aria-selected="true"] *,
		[role="tab"][aria-selected="true"],
		[role="tab"][aria-selected="true"] * {
			color: #EF4444 !important;
		}

		[data-baseweb="tab"][aria-selected="true"],
		[role="tab"][aria-selected="true"] {
			border-bottom: 2px solid #EF4444;
		}

		[data-baseweb="tab-highlight"] {
			background-color: #EF4444;
		}

		[data-testid="stAlert"] {
			border: 1px solid var(--qa-border);
			border-left: 3px solid var(--qa-amber);
			border-radius: 10px;
			background: var(--qa-surface);
			color: var(--qa-gold);
			box-shadow: 0 8px 22px rgba(0, 0, 0, 0.1);
			line-height: 1.55;
		}

		[data-testid="stAlert"] * {
			color: var(--qa-gold);
		}

		[data-testid="stExpander"] {
			border-color: var(--qa-border);
			border-radius: 10px;
			background: var(--qa-surface);
		}

		[data-testid="stCode"] {
			border: 1px solid var(--qa-border);
			border-radius: 10px;
		}

		[data-testid="stSpinner"] * {
			color: var(--qa-gold);
		}

		.qa-hero {
			position: relative;
			margin: 0.25rem 0 1.75rem;
			padding: clamp(1.5rem, 4vw, 3.25rem);
			overflow: hidden;
			border: 1px solid var(--qa-border);
			border-radius: 18px;
			background: linear-gradient(125deg, rgba(207, 172, 127, 0.09), rgba(190, 108, 17, 0.07) 58%, rgba(31, 49, 35, 0.4));
			box-shadow: 0 18px 48px rgba(0, 0, 0, 0.2);
		}

		.qa-eyebrow {
			margin-bottom: 0.9rem;
			color: var(--qa-amber);
			font-size: 0.74rem;
			font-weight: 700;
			letter-spacing: 0.16em;
		}

		.qa-hero h1 {
			margin: 0;
			color: var(--qa-gold) !important;
			font-family: Georgia, "Times New Roman", serif;
			font-size: clamp(2.2rem, 5vw, 3.65rem);
			font-weight: 500;
		}

		.qa-tagline {
			margin: 0.8rem 0 0.45rem;
			color: var(--qa-gold);
			font-size: 1.15rem;
			font-weight: 600;
		}

		.qa-description {
			max-width: 760px;
			margin: 0;
			color: var(--qa-gold);
			line-height: 1.7;
			opacity: 0.88;
		}

		.qa-feature-list {
			display: flex;
			flex-wrap: wrap;
			gap: 0.6rem;
			margin-top: 1.5rem;
		}

		.qa-feature {
			padding: 0.48rem 0.72rem;
			border: 1px solid var(--qa-border);
			border-radius: 999px;
			background: rgba(31, 49, 35, 0.56);
			color: var(--qa-gold);
			font-size: 0.68rem;
			font-weight: 650;
			letter-spacing: 0.09em;
		}

		.qa-footer {
			margin-top: 3rem;
			padding: 1.25rem 0 0.25rem;
			border-top: 1px solid var(--qa-border);
			color: var(--qa-gold);
			font-size: 0.85rem;
			text-align: center;
			opacity: 0.85;
		}

		.qa-footer strong {
			color: var(--qa-gold);
			font-weight: 650;
		}

		@media (max-width: 700px) {
			[data-testid="stMainBlockContainer"], .block-container {
				padding: 1.1rem 0.85rem 1.5rem;
			}

			[data-baseweb="tab-list"], [role="tablist"] {
				gap: 0;
				overflow-x: auto;
			}

			[data-baseweb="tab"], [role="tab"] {
				min-width: max-content;
				padding: 0.6rem 0.7rem;
				font-size: 0.86rem;
			}

			.qa-hero {
				margin-bottom: 1.25rem;
				border-radius: 14px;
			}

			.qa-feature-list {
				gap: 0.45rem;
			}
		}
		</style>
		""",
		unsafe_allow_html=True,
	)
