# ⚡ Electricity Plan Optimizer

A Streamlit application designed to help households choose the best electricity supplier. It dynamically analyzes high-granularity smart meter consumption data and simulates the total bills based on customizable time-of-use (TOU) tariffs.

## 🌟 Features
- **Flexible Data Ingestion**: Supports standard E-REDES export datasets (`.csv`) as well as tabular `.xlsx` Excel spreadsheets. The custom parser automatically detects your real metrics, intelligently skipping arbitrary metadata lines at the top of the file layout.
- **Dynamic Calculation Engine**: Instantly maps 15-minute intervals to their intended daily periods, mapping boundaries and intelligently wrapping across midnight boundaries.
- **Tariff Configurations**: Natively set up 1, 2, or 3 distinct rate periods (e.g., Vazio, Cheias, Pontas), and explicitly toggle application filters for weekends versus weekdays.
- **Interactive UI**: View comprehensive overall analytics, expandable cost breakdowns for debugging mismatched times, and graphical usage timelines.

## 🚀 Setup & Installation
This project tracks dependencies via `requirements.txt` and is designed to run isolated inside a virtual environment.

1. **Setup a Virtual Environment**
   Open a terminal in the root folder of the project:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## 💻 Running the Application
Whenever you want to use the app, ensure your virtual environment is activated, then run:

```bash
streamlit run app.py
```

A local web server will spin up and open a tab automatically in your default browser. 

### How to Use the App
- **Data Upload:** Drag and drop your `.csv` or `.xlsx` file into the sidebar on the left.
- **Select Metric (Canal):** Your data headers are parsed dynamically. If your file contains multiple streams (e.g., Energy Consumed vs. Energy Injected), just use the created dropdown string to pick the metric you want to measure. 
- **Configure the Plan:** Select how many rate periods you want your plan to have in the sidebar, designate the time ranges, input the pricing, and let the dashboard simulate your total estimate instantly!

## 🛑 Data Privacy Note
A `.gitignore` is already included to catch any `*.csv` or `*.xlsx` files from accidentally being uploaded into version control if you push this folder to GitHub. Please double-check to make sure you never commit your personal consumption datasets to public repositories!

## 🧪 Automated Testing
A rigorous unit testing suite comes enclosed to assert that all data processing layers (like Excel metadata skipping and chunk calculations) run cleanly.
To run the automated tests, simply execute the following in your activated environment:

```bash
python3 -m unittest test_engine.py
```
