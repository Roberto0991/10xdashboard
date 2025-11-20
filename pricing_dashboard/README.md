Political Risk Insurance Pricing Dashboard (Streamlit)

Run locally

1. Create and activate a virtual environment (optional but recommended):

   Windows (PowerShell)

   python -m venv .venv
   .\.venv\Scripts\Activate.ps1

2. Install dependencies:

   pip install -r requirements.txt

3. Launch the dashboard:

   streamlit run app.py

Project layout

pricing_dashboard/
├── app.py                  # Streamlit UI and orchestration
├── pricing_logic.py        # Core pricing and risk calculations
├── utils.py                # Helpers (validation, caching, formatting)
├── requirements.txt        # Python dependencies
└── README.md               # This file

Notes

- This dashboard runs independently from the Astro frontend in the repo root.
- You can deploy Streamlit to Streamlit Community Cloud or containerize it with Docker.

