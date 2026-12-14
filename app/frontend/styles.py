import streamlit as st


def load_css():
	st.markdown(
		"""
		<style>
		:root {
			color-scheme: light;
			--qa-background: #f6f8fc;
			--qa-navy: #172554;
			--qa-blue: #2563eb;
			--qa-blue-hover: #1d4ed8;
			--qa-border: #dbe3ef;
			--qa-text: #263449;
			--qa-muted: #64748b;
		}

		html, body, [data-testid="stAppViewContainer"] {
			background: var(--qa-background);
			color: var(--qa-text);
			font-family: "Segoe UI", "Helvetica Neue", sans-serif;
		}

		[data-testid="stMainBlockContainer"], .block-container {
			max-width: 1400px;
			padding: 2rem clamp(1rem, 3vw, 2.5rem) 3rem;
		}

		h1, h2, h3, h4, h5, h6 {
			color: var(--qa-navy);
			font-weight: 650;
		}

		p, label, [data-testid="stCaptionContainer"] {
			line-height: 1.55;
		}

		[data-testid="stCaptionContainer"] {
			color: var(--qa-muted);
		}

		[data-testid="stButton"] button,
		[data-testid="stDownloadButton"] button {
			min-height: 2.65rem;
			border: 1px solid var(--qa-blue);
			border-radius: 8px;
			background: var(--qa-blue);
			color: #fff;
			font-weight: 600;
			transition: background-color 140ms ease, border-color 140ms ease,
				box-shadow 140ms ease;
		}

		[data-testid="stButton"] button:hover,
		[data-testid="stDownloadButton"] button:hover {
			border-color: var(--qa-blue-hover);
			background: var(--qa-blue-hover);
			color: #fff;
			box-shadow: 0 2px 6px rgb(37 99 235 / 18%);
		}

		[data-testid="stButton"] button:focus-visible,
		[data-testid="stDownloadButton"] button:focus-visible {
			outline: 3px solid rgb(37 99 235 / 28%);
			outline-offset: 2px;
		}

		input, textarea,
		[data-baseweb="select"] > div,
		[data-testid="stDateInput"] input,
		[data-testid="stTimeInput"] input {
			border-radius: 8px !important;
		}

		input:focus, textarea:focus,
		[data-baseweb="select"] > div:focus-within {
			border-color: var(--qa-blue) !important;
			box-shadow: 0 0 0 2px rgb(37 99 235 / 14%) !important;
		}

		[data-testid="stFileUploader"] section {
			border: 1px dashed #9aabc2;
			border-radius: 10px;
			background: #fff;
			padding: 1rem;
		}

		[data-testid="stFileUploader"] section:hover {
			border-color: var(--qa-blue);
			background: #fbfdff;
		}

		[data-baseweb="tab-list"] {
			gap: 0.4rem;
			border-bottom: 1px solid var(--qa-border);
		}

		[data-baseweb="tab"] {
			min-height: 3rem;
			padding: 0.65rem 1rem;
			color: #475569;
			font-weight: 550;
		}

		[data-baseweb="tab"][aria-selected="true"] {
			color: var(--qa-blue);
		}

		[data-testid="stAlert"] {
			border-radius: 8px;
			box-shadow: none;
			line-height: 1.5;
		}

		@media (max-width: 700px) {
			[data-testid="stMainBlockContainer"], .block-container {
				padding: 1.25rem 1rem 2rem;
			}

			[data-baseweb="tab-list"] {
				gap: 0.1rem;
			}

			[data-baseweb="tab"] {
				padding: 0.55rem 0.65rem;
			}
		}
		</style>
		""",
		unsafe_allow_html=True,
	)
