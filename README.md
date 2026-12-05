# Capstone-Project

https://youtu.be/tV2Nuw0JPKE

How to run it
Install Python 3 and the required packages: pip install pandas matplotlib reportlab
Keep capstone_it_helpdesk.csv inside the data/ folder (it is already there in this repo).
From this folder, run the analysis: python capstone_sri.py (or open capstone_sri.ipynb and run all cells). This cleans the data, prints the findings, saves the charts to charts/ and saves data/clean_data.csv.
Build the PDF report from the saved charts: python make_report.py (creates capstone_sri_report.pdf).
What this project does

Analyzes about 5,000 IT help desk tickets (4,890 after cleaning) from a company that bills clients per ticket. Main finding: Security tickets lose 28.4% of their billing to credits (company average 5.2%), and credits rise sharply once resolution takes longer than 4 hours.

Assumption

Negative billed amounts are treated as credits issued to clients and are kept in the analysis.

AI disclosure

I used Claude (Anthropic) to help write and debug the code and to draft the report and video outline, with my instructor's permission. I ran the code on my own data and reviewed the results.
