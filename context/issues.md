# ⚠️ Known Issues & Troubleshooting Notes

* **Python 3.14 Bleeding-Edge Warning:**
  * *Status:* Resolved / Monitoring.
  * *Details:* PyTorch and standard C-extensions can occasionally present binary mismatches on Python 3.14. If PyTorch initialization errors occur, fall back to Python 3.12 LTS.

* **Browser `404 GET /favicon.ico` Warning:**
  * *Status:* Expected / Non-Issue.
  * *Details:* Browsers query root for tab icons when visiting API endpoints in browser tabs. Does not affect API operational status.